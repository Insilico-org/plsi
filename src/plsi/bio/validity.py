"""`plsi bio score-validity`: does a model-derived score separate experimental positives from negatives? AUROC with
its orientation frozen beforehand, a bootstrap interval that resamples the frozen stratification unit, the AUROC
over within-stratum pairs only (so a lab's or team's habits are not read as a property of the objects), and the frozen
decision rule: a signal only when the primary set's interval lies wholly above chance and, with a secondary set, its
stratified interval does too. Without a signal the score may describe, never rank."""

from __future__ import annotations

import random
from collections import defaultdict
from typing import Any

from plsi.bio.agreement import interval, rounded
from plsi.bio.flags import raise_flag
from plsi.bio.tables import number, rows
from plsi.bio.tuning import MIN_NULL_DRAWS
from plsi.errors import ValidationError
from plsi.vocab.bio import BioRule, ScoreDirection

FEW_POSITIVES = 15  # at or under this many positives the interval is wide: the check has little power

Item = tuple[float, int, str]  # score (oriented: higher = more likely positive), label 0/1, stratum


def _auroc(items: list[Item], within: bool) -> float | None:
    """P(a positive outscores a negative), ties counting half; `within`: only pairs from the same stratum."""
    groups: dict[str, list[Item]] = defaultdict(list)
    for it in items:
        groups[it[2] if within else ""].append(it)
    wins = total = 0.0
    for members in groups.values():
        pos = sorted(s for s, y, _ in members if y == 1)
        neg = sorted(s for s, y, _ in members if y == 0)
        if not pos or not neg:
            continue
        j = k = 0  # merge: count negatives below and equal to each positive
        for s in pos:
            while j < len(neg) and neg[j] < s:
                j += 1
            k = max(k, j)
            while k < len(neg) and neg[k] == s:
                k += 1
            wins += j + 0.5 * (k - j)
        total += len(pos) * len(neg)
    return wins / total if total else None


def _read(file: str, direction: ScoreDirection) -> tuple[list[Item], int]:
    """The scored items and how many failed (a blank score): failures are counted, never dropped silently."""
    items, failed = [], 0
    for n, r in enumerate(rows(file, ("id", "score", "label", "stratum")), start=2):
        if r["label"] not in ("0", "1"):
            raise ValidationError(f"line {n}: label {r['label']!r} is not 0 or 1", code="BAD_TABLE")
        score = number(r, "score", f"line {n}", optional=True)
        if score is None:
            failed += 1
            continue
        items.append((score if direction == ScoreDirection.HIGHER else -score, int(r["label"]), r["stratum"] or "-"))
    return items, failed


def _set(file: str, direction: ScoreDirection, draws: int, rng: random.Random, flags: list[str], name: str) -> dict[str, Any]:
    items, failed = _read(file, direction)
    pos = sum(y for _, y, _ in items)
    if pos == 0 or pos == len(items):
        raise ValidationError(f"the {name} set needs positives and negatives (has {pos} of {len(items)})",
                              code="BAD_TABLE")
    if len({s for s, _, _ in items}) == 1:
        raise_flag(flags, BioRule.DEGENERATE_SCORE, f"{name}: every object has the same score; it cannot be assessed")
    if pos <= FEW_POSITIVES:
        raise_flag(flags, BioRule.FEW_POSITIVES, f"{name}: {pos} positives; the interval is wide, the check weak")
    strata: dict[str, list[Item]] = defaultdict(list)
    for it in items:
        strata[it[2]].append(it)
    names = sorted(strata)
    boot_all, boot_within = [], []
    for _ in range(draws):  # resample whole strata, the frozen unit
        sample = [it for _ in names for it in strata[rng.choice(names)]]
        boot_all.append(_auroc(sample, False))
        boot_within.append(_auroc(sample, True))
    return {"items": len(items), "positives": pos, "failed": failed, "strata": len(names),
            "auroc": rounded(_auroc(items, False)), "auroc_ci": interval(boot_all),
            "auroc_within_strata": rounded(_auroc(items, True)), "auroc_within_strata_ci": interval(boot_within)}


def _above_chance(ci: list[float] | None) -> bool:
    return bool(ci) and ci[0] > 0.5


def score_validity(file: str, direction: str, bootstrap: int, seed: int, secondary: str | None = None) -> dict[str, Any]:
    """`file` (and `secondary`): id, score, label (1 positive, 0 negative), stratum (the frozen unit: team, lab,
    study). The orientation is given, never chosen from the result."""
    if bootstrap < MIN_NULL_DRAWS:
        raise ValidationError(f"at least {MIN_NULL_DRAWS} bootstrap draws", code="BAD_ARGUMENT")
    d, rng, flags = ScoreDirection(direction), random.Random(seed), []
    primary = _set(file, d, bootstrap, rng, flags, "primary")
    second = _set(secondary, d, bootstrap, rng, flags, "secondary") if secondary else None
    signal = BioRule.DEGENERATE_SCORE.value not in flags and _above_chance(primary["auroc_ci"]) and (
        second is None or _above_chance(second["auroc_within_strata_ci"]))
    return {"direction": direction, "bootstrap": bootstrap, "seed": seed, "primary": primary, "secondary": second,
            "verdict": "signal" if signal else "no_signal",
            "licenses": ("rank within the tested range, with the interval" if signal else
                         "describe where the model places objects; never rank or call a shortlist a nomination"),
            "flags": flags}
