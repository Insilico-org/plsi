"""Attention points for the weekly report: the facts the hub turns into plain advice. Code counts, the hub judges.

- `not_worn`: per tracker that sent something in the WORN_BASE_DAYS before the week, the days of the week it sent
  nothing (sources measured by hand are never "not worn").
- `outliers`: per daily measure, the days of the week at least OUTLIER_SD standard deviations from the daily values of
  the OUTLIER_BASE_DAYS before the week.
- `checkup`: the newest lab result (`results.group`), its age in months, whether a checkup is
  due (CHECKUP_DUE_MONTHS), and the newest result of each test that the lab flagged or that sits outside its printed
  range."""

from __future__ import annotations

from datetime import date, timedelta
from operator import itemgetter
from statistics import fmean, pstdev
from typing import Any

from plsi.life import wearables
from plsi.life.results import outside, ref_range, title, value
from plsi.reports.measures import measurements, week_from
from plsi.tuning import CHECKUP_DUE_MONTHS, OUTLIER_BASE_DAYS, OUTLIER_MIN_DAYS, OUTLIER_SD, WORN_BASE_DAYS


def not_worn(instance: str, end: date) -> list[dict[str, Any]]:
    start = week_from(end)
    week = [start + timedelta(days=k) for k in range(7)]
    return [{"source": src, "days": [d.isoformat() for d in week if d not in seen]}
            for src, seen in sorted(wearables.tracked_days(instance).items())
            if any(start - timedelta(days=WORN_BASE_DAYS) <= d < start for d in seen) and not set(week) <= seen]


def outliers(series: dict[str, tuple[str, dict[date, float]]], labels: dict[str, str], end: date) -> list[dict[str, Any]]:
    """`series`: metric -> (unit, day -> value), as the weekly report charts it; `labels`: metric -> its words."""
    start = week_from(end)
    out = []
    for metric, (unit, days) in series.items():
        base = [v for d, v in days.items() if start - timedelta(days=OUTLIER_BASE_DAYS) <= d < start]
        if len(base) < OUTLIER_MIN_DAYS or (sd := pstdev(base)) == 0:
            continue
        usual = fmean(base)
        for d, v in sorted(days.items()):
            if start <= d <= end and abs(z := (v - usual) / sd) >= OUTLIER_SD:
                out.append({"date": d.isoformat(), "metric": metric, "label": labels.get(metric, metric), "value": round(v, 2),
                            "unit": unit, "usual": round(usual, 2), "sd_from_usual": round(z, 2)})
    return sorted(out, key=itemgetter("date", "label"))


def checkup(instance: str, today: date) -> dict[str, Any]:
    labs = measurements(instance)
    if not labs:
        return {"last_result": None, "months_since": None, "due": True, "flagged": []}
    last = labs[-1].effective_at.date()
    months = (today.year - last.year) * 12 + today.month - last.month - (today.day < last.day)
    newest = {title(o).lower(): o for o in labs}
    flagged = [{"test": title(o), "value": value(o), "unit": o.unit or "", "date": o.effective_at.date().isoformat(),
                "range": ref_range(o), "flag": o.flag.value if o.flag else None} for o in newest.values() if outside(o)]
    return {"last_result": last.isoformat(), "months_since": months, "due": months >= CHECKUP_DUE_MONTHS,
            "flagged": sorted(flagged, key=itemgetter("test"))}
