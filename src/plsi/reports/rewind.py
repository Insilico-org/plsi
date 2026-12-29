"""`plsi rewind`: the user's year with PLSI, as facts for the year-end Rewind cards. Code counts, the hub and
Visualizer choose and draw.

- `measures`: per daily measure (its primary source, as the weekly report reads it) the days with data, the year's
  mean and sum, each month's mean, the highest and lowest day, the longest run of days with data, last year's mean
  (when there is one), and per `--goal` (`metric>=value` or `metric<=value`) the days that met it and the longest
  run of them; steps also `about_km` (REWIND_STEP_M a step).
- `record`: what was added this year: entries by kind, clinical results and distinct tests, documents, each test's
  first and last result of the year with the change, the tests that came back into their printed range and those
  that left it; meals logged, plans made and adopted, predictions scored.
- `gaps`: what keeps the Rewind from being complete, for the "almost ready" notice: per tracker the months (up to
  this one) with fewer than REWIND_MONTH_DAYS days (months before its first day included: an older export may hold
  them), no tracker at all, no clinical result this year.

- `lifespan`: `plsi lifespan show --year`: the expected total lifespan by month, the year's newest month and its
  change since the same month a year before.

Written to `<instance>/reports/rewind-<year>.json`."""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from datetime import date, timedelta
from statistics import fmean
from typing import Any

from plsi import clock, files
from plsi.errors import ValidationError
from plsi.life import meals, wearables
from plsi.life.models import Observation
from plsi.life.results import outside, title
from plsi.life.store import EventStore
from plsi.paths import reports_dir
from plsi.policy.fold import plans
from plsi.reports import lifespan
from plsi.reports.measures import coordinate_labels, daily_measures, measure_label, measurements
from plsi.tuning import (MONTH_MIN_DAYS, REWIND_MONTH_DAYS, REWIND_NUDGE_FROM, REWIND_OFFER_FROM, REWIND_SEASON_END,
                         REWIND_STEP_M)
from plsi.vocab import EventType, ObservationKind

_GOAL = re.compile(r"^([A-Za-z0-9_.\-]+)\s*(>=|<=)\s*(-?\d+(?:\.\d+)?)$")


def _longest(days: list[date]) -> dict[str, Any]:
    best = (0, None, None)
    run, start, prev = 0, None, None
    for d in sorted(days):
        if prev is not None and d - prev == timedelta(days=1):
            run += 1
        else:
            run, start = 1, d
        if run > best[0]:
            best = (run, start, d)
        prev = d
    return {"days": best[0], "from": best[1] and best[1].isoformat(), "to": best[2] and best[2].isoformat()}


def _goals(goals: list[str] | None) -> list[tuple[str, str, float]]:
    out = []
    for g in goals or []:
        if not (m := _GOAL.match(g.strip())):
            raise ValidationError(f"goal {g!r} is metric>=value or metric<=value", code="BAD_GOAL", hint="steps>=10000")
        out.append((m[1], m[2], float(m[3])))
    return out


def _measures(instance: str, year: int, goals: list[tuple[str, str, float]]) -> list[dict[str, Any]]:
    names = coordinate_labels(instance)
    out = []
    for metric, (unit, days) in daily_measures(instance).items():
        this = {d: v for d, v in days.items() if d.year == year}
        if not this:
            continue
        before = [v for d, v in days.items() if d.year == year - 1]
        months: dict[int, list[float]] = defaultdict(list)
        for d, v in this.items():
            months[d.month].append(v)
        top, low = max(this, key=this.__getitem__), min(this, key=this.__getitem__)
        item = {"metric": metric, "label": measure_label(metric, names), "unit": unit, "days": len(this),
                "mean": round(fmean(this.values()), 2), "sum": round(sum(this.values()), 2),
                "months": {f"{year}-{m:02d}": round(fmean(v), 2) for m, v in sorted(months.items()) if len(v) >= MONTH_MIN_DAYS},
                "highest": {"date": top.isoformat(), "value": round(this[top], 2)},
                "lowest": {"date": low.isoformat(), "value": round(this[low], 2)},
                "longest_tracked": _longest(list(this)), "last_year_mean": round(fmean(before), 2) if before else None,
                "goals": []}
        if metric == "steps":
            item["about_km"] = round(item["sum"] * REWIND_STEP_M / 1000)
        for g_metric, op, value in goals:
            if g_metric == metric:
                met = [d for d, v in this.items() if (v >= value if op == ">=" else v <= value)]
                item["goals"].append({"goal": f"{metric}{op}{value:g}", "days": len(met), "longest": _longest(met)})
        out.append(item)
    return out


def _record(instance: str, year: int) -> dict[str, Any]:
    store = EventStore(instance)
    added = [e.payload for e in store.events(EventType.OBSERVATION) if e.recorded_at.year == year]
    by: dict[str, list[Observation]] = defaultdict(list)
    for o in measurements(instance):
        if o.effective_at.year == year:
            by[title(o)].append(o)
    tests = []
    for name, rows in sorted(by.items()):
        first, last = rows[0], rows[-1]
        change = None
        if len(rows) > 1 and first.value_quantity and last.value_quantity is not None and first.unit == last.unit:
            change = round((last.value_quantity - first.value_quantity) / abs(first.value_quantity) * 100, 1)
        tests.append({"test": name, "unit": last.unit or "", "results": len(rows), "change_pct": change,
                      **{k: {"date": o.effective_at.date().isoformat(), "value": o.value_quantity, "in_range": not outside(o)}
                         for k, o in (("first", first), ("last", last))}})
    moved = [t for t in tests if t["results"] > 1 and t["first"]["in_range"] != t["last"]["in_range"]]
    views = [v for v in plans(instance).values() if v.plan.created_at.year == year]
    eaten = [m for m in meals.show(instance)["meals"] if m["eaten_on"].startswith(str(year))]
    return {"entries": len(added), "by_kind": dict(Counter(o.kind.value for o in added)),
            "clinical_results": sum(map(len, by.values())), "tests": tests,
            "documents": sum(o.kind == ObservationKind.ARTIFACT for o in added),
            "back_in_range": [t["test"] for t in moved if t["last"]["in_range"]],
            "left_range": [t["test"] for t in moved if not t["last"]["in_range"]],
            "meals": len(eaten), "meal_days": len({m["eaten_on"] for m in eaten}),
            "plans": len(views), "plans_adopted": sum(v.adoption is not None for v in views),
            "predictions_scored": sum(e.recorded_at.year == year for e in store.events(EventType.PREDICTION_SCORE))}


def _gaps(instance: str, year: int, today: date, has_results: bool) -> list[dict[str, Any]]:
    days = {src: {d for d in seen if d.year == year} for src, seen in wearables.tracked_days(instance).items()}
    days = {src: seen for src, seen in days.items() if seen}
    last_month = today.month if today.year == year else 12
    gaps = []
    for source, seen in sorted(days.items()):
        counts = Counter(d.month for d in seen)
        short = [{"month": f"{year}-{m:02d}", "days": counts[m]} for m in range(1, last_month + 1)
                 if counts[m] < min(REWIND_MONTH_DAYS, today.day - 1 if (year, m) == (today.year, today.month) else 31)]
        if short:
            gaps.append({"kind": "tracker_months", "source": source, "first_day": min(seen).isoformat(), "months": short})
    if not days:
        gaps.append({"kind": "no_tracker"})
    if not has_results:
        gaps.append({"kind": "no_clinical_results"})
    return gaps


def season(instance: str, today: date) -> dict[str, Any] | None:
    """For the weekly report from REWIND_NUDGE_FROM to REWIND_SEASON_END: {year, gaps, offer} of the coming Rewind:
    the gaps it would miss, so a user with thin data can sync devices and send records in time, and `offer`, true
    from REWIND_OFFER_FROM, when the Rewind itself is offered. None outside that window."""
    now = (today.month, today.day)
    if now >= REWIND_NUDGE_FROM:
        year = today.year
    elif now <= REWIND_SEASON_END:
        year = today.year - 1
    else:
        return None
    has_results = any(o.effective_at.year == year for o in measurements(instance))
    return {"year": year, "gaps": _gaps(instance, year, today, has_results),
            "offer": now >= REWIND_OFFER_FROM or now <= REWIND_SEASON_END}


def rewind(instance: str, year: int | None = None, goal: list[str] | None = None) -> dict[str, Any]:
    """`plsi rewind --instance N [--year Y] [--goal steps>=10000 ...]`: default year: this one, in January the last.
    Returns {path, year, measures, record, lifespan, gaps}."""
    today = clock.now().date()
    year = year or (today.year - 1 if today.month == 1 else today.year)
    if year > today.year:
        raise ValidationError(f"{year} has not started yet", code="BAD_YEAR", hint=f"--year {today.year} or earlier")
    goals = _goals(goal)
    measures = _measures(instance, year, goals)
    if unknown := sorted({g[0] for g in goals} - {m["metric"] for m in measures}):
        raise ValidationError(f"no {', '.join(unknown)} recorded in {year}", code="BAD_GOAL",
                              hint="goals name a measure the year has: " + (", ".join(m["metric"] for m in measures) or "none yet"))
    record = _record(instance, year)
    doc = {"year": year, "as_of": today.isoformat(), "measures": measures,
           "record": record, "lifespan": lifespan.show(instance, year), "gaps": _gaps(instance, year, today, bool(record["clinical_results"]))}
    path = reports_dir(instance) / f"rewind-{year}.json"
    files.atomic_write_json(path, doc, private=True)
    return {"path": str(path), **doc}
