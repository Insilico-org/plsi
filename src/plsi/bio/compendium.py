"""Cross-study comparison of contrasts: the contrast table (`plsi bio contrasts`), the profile table (features x
contrasts) and the pairwise similarity both later checks share. Vocabulary is generic: a contrast belongs to a
study (the unit of independence) and a group, and may share its control arm with others (`control_group`)."""

from __future__ import annotations

import math
from collections import Counter, defaultdict
from dataclasses import dataclass
from typing import Any

from plsi.bio import stats
from plsi.bio.flags import raise_flag
from plsi.bio.tables import genes, number, rows
from plsi.errors import ValidationError
from plsi.vocab.bio import BioRule, Similarity

CONTRAST_COLUMNS = ("contrast_id", "study_id", "group", "case", "control", "control_group", "status", "reason")
STATUSES = ("accepted", "held", "rejected", "demoted")


@dataclass(frozen=True)
class Contrast:
    id: str
    study: str
    group: str
    control_group: str


def _samples(cell: str) -> list[str]:
    return [s.strip() for s in cell.split(";") if s.strip()]


def contrasts(file: str, min_per_arm: int, min_studies: int, samples: str | None = None) -> dict[str, Any]:
    """Check the contrast table before any effect is computed: a sample in both arms of a contrast or as a case of two
    accepted contrasts (`reused_sample`, blocking), an accepted arm under `min_per_arm` (`thin_arm`), a group in
    fewer than `min_studies` studies (`few_clusters`: descriptive only), sample ids missing from `samples` (one id
    per line, the materialised data), every non-accepted row with a reason; counts by group, study and status."""
    table, flags, problems = rows(file, CONTRAST_COLUMNS), [], []
    known = set(genes(samples)) if samples else None
    seen_ids, case_of = set(), defaultdict(list)
    for n, r in enumerate(table, start=2):
        cid, status = r["contrast_id"], r["status"].lower()
        if not cid or cid in seen_ids:
            problems.append(f"line {n}: contrast_id {cid!r} is empty or repeated")
        seen_ids.add(cid)
        if status not in STATUSES:
            problems.append(f"line {n}: status {r['status']!r} is not one of {', '.join(STATUSES)}")
        if status != "accepted" and not r["reason"]:
            problems.append(f"line {n}: {cid} is {status} with no reason")
        if status != "accepted":
            continue
        case, control = _samples(r["case"]), _samples(r["control"])
        if both := sorted(set(case) & set(control)):
            raise_flag(flags, BioRule.REUSED_SAMPLE, f"{cid}: {', '.join(both[:5])} in both arms")
        if min(len(case), len(control)) < min_per_arm:
            raise_flag(flags, BioRule.THIN_ARM, f"{cid}: arms of {len(case)} and {len(control)}, under {min_per_arm}")
        if known is not None and (missing := [s for s in case + control if s.upper() not in known]):
            problems.append(f"line {n}: {cid} names samples not in the data: {', '.join(missing[:5])}")
        for s in case:
            case_of[s].append(cid)
    for s, cids in case_of.items():
        if len(cids) > 1:
            raise_flag(flags, BioRule.REUSED_SAMPLE, f"sample {s} is a case in {', '.join(cids[:4])}")
    accepted = [r for r in table if r["status"].lower() == "accepted"]
    studies = defaultdict(set)
    for r in accepted:
        studies[r["group"]].add(r["study_id"])
    descriptive = sorted(g for g, s in studies.items() if len(s) < min_studies)
    if descriptive:
        raise_flag(flags, BioRule.FEW_CLUSTERS, f"groups in fewer than {min_studies} studies: {', '.join(descriptive)}")
    shared = Counter(r["control_group"] for r in accepted if r["control_group"])
    if problems:
        raise ValidationError(f"{len(problems)} problems in the contrast table", code="BAD_TABLE",
                              hint="; ".join(problems[:10]))
    return {"contrasts": len(table), "by_status": dict(Counter(r["status"].lower() for r in table)),
            "accepted_by_group": {g: {"contrasts": sum(1 for r in accepted if r["group"] == g), "studies": len(s)}
                                  for g, s in sorted(studies.items())},
            "studies": len({r["study_id"] for r in accepted}), "descriptive_groups": descriptive,
            "shared_controls": {c: k for c, k in shared.items() if k > 1}, "flags": flags}


def accepted(file: str) -> dict[str, Contrast]:
    return {r["contrast_id"]: Contrast(r["contrast_id"], r["study_id"], r["group"], r["control_group"])
            for r in rows(file, CONTRAST_COLUMNS) if r["status"].lower() == "accepted"}


def profiles(file: str, keep: dict[str, Contrast], drop: str | None) -> tuple[dict[str, list[float]], list[str], int]:
    """{contrast: values over the features every kept contrast has}, the features, and how many `drop` removed. The
    file is wide: a `feature` column, then one column per contrast id; a blank or NA cell leaves that feature out."""
    table = rows(file, ("feature",))
    if missing := [c for c in keep if c not in table[0]] if table else list(keep):
        raise ValidationError(f"the profile table has no column for {', '.join(missing[:5])}", code="BAD_TABLE",
                              hint="one column per accepted contrast_id")
    dropped = {g.upper() for g in genes(drop)} if drop else set()
    feats, out, removed = [], {c: [] for c in keep}, 0
    for n, r in enumerate(table, start=2):
        if r["feature"].upper() in dropped:
            removed += 1
            continue
        values = {c: number(r, c, f"line {n}", optional=True) for c in keep}
        if any(v is None for v in values.values()):
            continue
        feats.append(r["feature"])
        for c, v in values.items():
            out[c].append(v)
    if len(feats) < 3:
        raise ValidationError(f"{len(feats)} features shared by every contrast", code="BAD_TABLE",
                              hint="a demoted contrast with undefined values goes out of the contrast table")
    return out, feats, removed


def similar(a: list[float], b: list[float], metric: Similarity) -> float:
    r = stats.spearman(a, b) if metric == Similarity.SPEARMAN else stats.pearson(a, b)
    return 0.0 if r is None or math.isnan(r) else r


def pairs(cs: dict[str, Contrast], prof: dict[str, list[float]], metric: Similarity) -> tuple[list[tuple[str, str, float]], dict[str, int]]:
    """Every pair from different studies that do not share a control arm, with its similarity, and how many pairs
    each filter removed: within-study and shared-control pairs carry batch and control noise that looks like
    agreement."""
    ids, out, removed = sorted(cs), [], {"within_study": 0, "shared_control": 0}
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            if cs[a].study == cs[b].study:
                removed["within_study"] += 1
            elif cs[a].control_group and cs[a].control_group == cs[b].control_group:
                removed["shared_control"] += 1
            else:
                out.append((a, b, similar(prof[a], prof[b], metric)))
    return out, removed
