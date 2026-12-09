"""`plsi bio reference`: how close each group of contrasts is to a reference profile, and how good the reference is.
Per group the similarity to the reference (averaged within study, then across studies), a feature-permutation null,
how often it is the closest group under a study bootstrap; from the reference's split halves its reliability
(Spearman-Brown), each group's ceiling sqrt(rel_reference x rel_group) and the disattenuated similarity, given beside
the observed one, never instead of it."""

from __future__ import annotations

import math
import random
from collections import Counter, defaultdict
from statistics import fmean, median
from typing import Any

from plsi.bio import compendium
from plsi.bio.agreement import interval, rounded
from plsi.bio.flags import raise_flag
from plsi.bio.tables import number, rows
from plsi.bio.tuning import MIN_NULL_DRAWS
from plsi.errors import ValidationError
from plsi.vocab.bio import BioRule, Similarity


def _vector(file: str, feats: list[str], columns: tuple[str, ...]) -> dict[str, list[float]]:
    """{column: values in `feats` order} from a table keyed by `feature`; a feature it lacks is an error."""
    table = {r["feature"]: r for r in rows(file, ("feature", *columns))}
    if missing := [f for f in feats if f not in table]:
        raise ValidationError(f"{file} lacks {len(missing)} profile features ({', '.join(missing[:5])})",
                              code="BAD_TABLE", hint="the reference must cover every feature compared")
    return {c: [float(number(table[f], c, f"feature {f}") or 0.0) for f in feats] for c in columns}


def _halves(file: str, feats: list[str], metric: Similarity) -> list[float]:
    """Similarity of the two halves in each split of the reference's independent units (split, feature, a, b)."""
    by: dict[str, dict[str, tuple[float, float]]] = defaultdict(dict)
    for n, r in enumerate(rows(file, ("split", "feature", "a", "b")), start=2):
        by[r["split"]][r["feature"]] = (float(number(r, "a", f"line {n}") or 0.0), float(number(r, "b", f"line {n}") or 0.0))
    out = []
    for split, vals in by.items():
        if missing := [f for f in feats if f not in vals]:
            raise ValidationError(f"split {split} lacks {len(missing)} features", code="BAD_TABLE")
        out.append(compendium.similar([vals[f][0] for f in feats], [vals[f][1] for f in feats], metric))
    return out


def _group_means(sim: dict[str, float], cs: dict[str, compendium.Contrast], weight: dict[str, float] | None = None
                 ) -> dict[str, float]:
    """Per group: the mean over its studies of each study's mean similarity (a study with many contrasts counts
    once), weighted by bootstrap copies when given."""
    per: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    for c, r in sim.items():
        per[cs[c].group][cs[c].study].append(r)
    out = {}
    for g, studies in per.items():
        w = {s: (1.0 if weight is None else weight.get(s, 0.0)) for s in studies}
        total = sum(w.values())
        if total:
            out[g] = sum(w[s] * fmean(v) for s, v in studies.items()) / total
    return out


def reference(contrasts: str, profiles: str, ref: str, metric: str, permutations: int, bootstrap: int, seed: int,
              win_share: float, halves: str | None = None, drop: str | None = None) -> dict[str, Any]:
    """Every scientific choice is given: the metric, permutation and bootstrap counts, the seed and `win_share`, the
    share of bootstrap draws a group must be closest in before it is called the closest. `drop` (one feature per line)
    removes the features that define the groups or the reference from both sides (circularity)."""
    if min(permutations, bootstrap) < MIN_NULL_DRAWS:
        raise ValidationError(f"at least {MIN_NULL_DRAWS} permutations and bootstrap draws", code="BAD_ARGUMENT")
    if not 0.5 <= win_share <= 1.0:
        raise ValidationError("--win-share is a share from 0.5 to 1", code="BAD_ARGUMENT")
    m, flags = Similarity(metric), []
    cs = compendium.accepted(contrasts)
    prof, feats, removed = compendium.profiles(profiles, cs, drop)
    target = _vector(ref, feats, ("value",))["value"]
    sim = {c: compendium.similar(v, target, m) for c, v in prof.items()}
    observed = _group_means(sim, cs)
    rng = random.Random(seed)
    null = defaultdict(list)
    for _ in range(permutations):
        shuffled = target[:]
        rng.shuffle(shuffled)
        for g, v in _group_means({c: compendium.similar(p, shuffled, m) for c, p in prof.items()}, cs).items():
            null[g].append(v)
    names = sorted({c.study for c in cs.values()})
    wins, draws = Counter(), defaultdict(list)
    for _ in range(bootstrap):
        copies = Counter(rng.choice(names) for _ in names)
        means = _group_means(sim, cs, {s: float(k) for s, k in copies.items()})
        for g, v in means.items():
            draws[g].append(v)
        if means:
            wins[max(means, key=lambda g: means[g])] += 1
    rel_ref, split, r = None, [], 0.0
    if halves:
        split = _halves(halves, feats, m)
        r = median(split)
        rel_ref = 2 * r / (1 + r) if r > -1 else None
    found, _ = compendium.pairs(cs, prof, m)
    groups = {}
    for g in sorted(observed):
        same = [r for a, b, r in found if cs[a].group == g and cs[b].group == g]
        rel_g = fmean(same) if same else None
        ceiling = math.sqrt(rel_ref * rel_g) if rel_ref and rel_g and rel_ref > 0 and rel_g > 0 else None
        groups[g] = {"similarity": rounded(observed[g]), "ci": interval(draws[g]),
                     "p_feature_null": (1 + sum(1 for v in null[g] if v >= observed[g])) / (1 + len(null[g])),
                     "closest_share": round(wins[g] / bootstrap, 4), "reliability": rounded(rel_g),
                     "ceiling": rounded(ceiling), "disattenuated": rounded(observed[g] / ceiling) if ceiling else None}
        if rel_g is None:
            raise_flag(flags, BioRule.FEW_CLUSTERS, f"{g}: no cross-study pair, so no reliability or ceiling")
    best = max(groups, key=lambda g: groups[g]["closest_share"]) if groups else None
    out = {"features": len(feats), "features_dropped": removed, "metric": metric, "permutations": permutations,
           "bootstrap": bootstrap, "seed": seed, "groups": groups,
           "closest": best if best and groups[best]["closest_share"] >= win_share else None,
           "win_share": win_share, "flags": flags}
    if halves:
        out["reference"] = {"splits": len(split), "r_half_median": rounded(r), "r_half_range": [rounded(min(split)), rounded(max(split))],
                            "reliability": rounded(rel_ref)}
    return out
