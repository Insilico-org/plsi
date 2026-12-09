"""`plsi bio similarity`: do groups of contrasts from different studies agree? D = mean same-group similarity minus
mean cross-group similarity over independent pairs (`compendium.pairs`), globally and per pair of groups, with a free
and a within-study permutation null, study-bootstrap intervals that never pair a study with its own copy, BH across
the pairwise family, and the shared core (the mean cross-group similarity)."""

from __future__ import annotations

import math
import random
from collections import Counter, defaultdict
from itertools import combinations
from statistics import median
from typing import Any

from plsi.bio import compendium, stats
from plsi.bio.flags import raise_flag
from plsi.bio.tuning import ALPHA, MIN_NULL_DRAWS
from plsi.errors import ValidationError
from plsi.vocab.bio import BioRule, Similarity

Pair = tuple[int, int, float]  # contrast index a, b, similarity


def _d(pairs: list[Pair], label: list[str], weight: list[float] | None = None,
       keep: frozenset[str] | None = None) -> tuple[float | None, float | None]:
    """(D, core) over `pairs`: same-group minus cross-group weighted means; `keep` limits to two groups (pairwise D:
    A-A and B-B pairs against A-B pairs). None where a side has no pair."""
    s = [0.0, 0.0, 0.0, 0.0]  # same sum, same weight, cross sum, cross weight
    for a, b, r in pairs:
        la, lb = label[a], label[b]
        if keep is not None and (la not in keep or lb not in keep):
            continue
        w = 1.0 if weight is None else weight[a] * weight[b]
        if w == 0:
            continue
        k = 0 if la == lb else 2
        s[k] += w * r
        s[k + 1] += w
    core = s[2] / s[3] if s[3] else None
    return (s[0] / s[1] - core if s[1] and core is not None else None), core


def _shuffle(label: list[str], blocks: list[list[int]], rng: random.Random) -> list[str]:
    out = list(label)
    for idx in blocks:
        vals = [label[i] for i in idx]
        rng.shuffle(vals)
        for i, v in zip(idx, vals):
            out[i] = v
    return out


def _distinct(label: list[str], blocks: list[list[int]]) -> float:
    """log10 of the number of distinct within-study relabellings (a multinomial per study)."""
    total = 0.0
    for idx in blocks:
        counts = Counter(label[i] for i in idx)
        total += math.lgamma(len(idx) + 1) - sum(math.lgamma(c + 1) for c in counts.values())
    return total / math.log(10)


def _p(null: list[float | None], observed: float | None) -> float | None:
    vals = [v for v in null if v is not None]
    if observed is None or not vals:
        return None
    return (1 + sum(1 for v in vals if v >= observed)) / (1 + len(vals))


def interval(draws: list[float | None]) -> list[float] | None:
    vals = sorted(v for v in draws if v is not None)
    if len(vals) < 20:
        return None
    return [round(vals[int(0.025 * (len(vals) - 1))], 4), round(vals[int(0.975 * (len(vals) - 1))], 4)]


def similarity(contrasts: str, profiles: str, metric: str, permutations: int, bootstrap: int, seed: int,
               min_studies: int, alpha: float = ALPHA, drop: str | None = None) -> dict[str, Any]:
    """Every scientific choice is given, none defaulted: the metric, the permutation and bootstrap counts, the seed and
    the minimum studies per group (a group under it is descriptive and left out of the pairwise tests)."""
    if min(permutations, bootstrap) < MIN_NULL_DRAWS:
        raise ValidationError(f"at least {MIN_NULL_DRAWS} permutations and bootstrap draws", code="BAD_ARGUMENT")
    cs = compendium.accepted(contrasts)
    prof, feats, removed_feats = compendium.profiles(profiles, cs, drop)
    found, removed = compendium.pairs(cs, prof, Similarity(metric))
    ids = sorted(cs)
    at = {c: i for i, c in enumerate(ids)}
    label, study = [cs[c].group for c in ids], [cs[c].study for c in ids]
    pairs = [(at[a], at[b], r) for a, b, r in found]
    flags: list[str] = []
    by_study: dict[str, list[int]] = defaultdict(list)
    for i, s in enumerate(study):
        by_study[s].append(i)
    blocks, everyone = list(by_study.values()), [list(range(len(ids)))]
    n_studies = {g: len({study[i] for i in range(len(ids)) if label[i] == g}) for g in set(label)}
    tested = sorted(g for g, n in n_studies.items() if n >= min_studies)
    if few := sorted(set(n_studies) - set(tested)):
        raise_flag(flags, BioRule.FEW_CLUSTERS, f"descriptive only (under {min_studies} studies): {', '.join(few)}")
    distinct = _distinct(label, blocks)
    if distinct < math.log10(permutations):
        raise_flag(flags, BioRule.FEW_PERMUTATIONS, f"the within-study null has about 10^{distinct:.1f} distinct "
                   f"relabellings, fewer than the {permutations} asked for")
    rng = random.Random(seed)
    free = [_shuffle(label, everyone, rng) for _ in range(permutations)]
    within = [_shuffle(label, blocks, rng) for _ in range(permutations)]
    names = sorted(by_study)
    weights = []
    for _ in range(bootstrap):  # resample studies; a contrast's weight is its study's copies, so copies never pair
        counts = Counter(rng.choice(names) for _ in names)
        weights.append([float(counts[s]) for s in study])
    d, core = _d(pairs, label)
    out: dict[str, Any] = {
        "contrasts": len(ids), "studies": len(names), "features": len(feats), "features_dropped": removed_feats,
        "pairs": len(pairs), "pairs_removed": removed, "metric": metric, "permutations": permutations,
        "bootstrap": bootstrap, "seed": seed, "within_study_distinct_log10": round(distinct, 2),
        "global": {"d": rounded(d), "d_ci": interval([_d(pairs, label, w)[0] for w in weights]),
                   "p_free": _p([_d(pairs, x)[0] for x in free], d),
                   "p_within_study": _p([_d(pairs, x)[0] for x in within], d),
                   "core": rounded(core), "core_ci": interval([_d(pairs, label, w)[1] for w in weights])},
        "groups": {g: _coherence(pairs, label, g, n_studies[g]) for g in sorted(n_studies)},
    }
    leave = {}
    for g in tested:
        rest = frozenset(tested) - {g}
        if len(rest) >= 2:
            leave[g] = rounded(_d(pairs, label, keep=rest)[0])
    out["global"]["d_without_group"] = leave
    rows = []
    for a, b in combinations(tested, 2):
        keep = frozenset((a, b))
        obs = _d(pairs, label, keep=keep)[0]
        rows.append({"groups": [a, b], "d": rounded(obs), "ci": interval([_d(pairs, label, w, keep)[0] for w in weights]),
                     "p_free": _p([_d(pairs, x, keep=keep)[0] for x in free], obs),
                     "p_within_study": _p([_d(pairs, x, keep=keep)[0] for x in within], obs)})
    for key in ("p_free", "p_within_study"):
        ok = [r for r in rows if r[key] is not None]
        for r, q in zip(ok, stats.bh([r[key] for r in ok])):
            r[key.replace("p_", "q_")] = round(q, 4)
    for r in rows:
        r["different"] = bool(r.get("q_free") is not None and r["q_free"] < alpha and r["ci"] and r["ci"][0] > 0)
    out["pairwise"], out["alpha"], out["flags"] = rows, alpha, flags
    return out


def _coherence(pairs: list[Pair], label: list[str], g: str, studies: int) -> dict[str, Any]:
    same = [r for a, b, r in pairs if label[a] == g and label[b] == g]
    return {"studies": studies, "contrasts": label.count(g), "same_group_pairs": len(same),
            "mean_same_group": rounded(sum(same) / len(same)) if same else None,
            "median_same_group": rounded(median(same)) if same else None}


def rounded(x: float | None) -> float | None:
    return None if x is None else round(x, 4)
