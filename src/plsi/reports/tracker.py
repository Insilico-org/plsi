"""The daily-habit sheets of the doctor's workbook, newest first: the daily tracker (each tracked measure with the
source it came from that day, the food diary's day totals and the alcohol they imply), weekly trends from a chosen
weekday, and the workouts.

The alcohol estimate is arithmetic: a day's energy beyond its carbohydrate, protein and fat (KCAL_PER_GRAM), in
standard drinks of KCAL_PER_STD_DRINK; only for a day with all four amounts."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, timedelta
from statistics import fmean
from typing import Any

from plsi.life import wearables
from plsi.reports.measures import DRINKS, EXCESS, Table, coordinate_labels, diary, measure_label, shown
from plsi.vocab import Weekday

FIRST = ("steps", "sleep_duration", "nap_duration", "resting_heart_rate", "hrv_sdnn", "hrv_rmssd", "weight")


def _order(metric: str) -> tuple[int, str]:
    return (FIRST.index(metric), "") if metric in FIRST else (len(FIRST), metric)


def _measures(instance: str) -> tuple[Table, Table, dict[date, Any]]:
    """(measure columns, their source columns, the steps days)."""
    names = coordinate_labels(instance)
    values: Table = {}
    sources: Table = {}
    series = wearables.series(instance, fill=True)
    for metric in sorted(series, key=_order):
        unit, days = shown(*series[metric][:2])
        name = measure_label(metric, names)
        values[f"{name} ({unit})" if unit else name] = days
        sources[f"{name} source"] = {d: s.replace("/", " · ") for d, s in series[metric][2].items()}
    return values, sources, series["steps"][1] if "steps" in series else {}


def _round(v: Any) -> Any:
    return round(v, 2) if isinstance(v, float) else v


def sheets(instance: str, week_start: str = Weekday.MON.value) -> dict[str, list[list[Any]]]:
    """{"Daily Tracker", "Weekly Trends (<Day>-Start)", "Recent Workouts"}: rows with a header, newest first."""
    values, sources, steps = _measures(instance)
    food = diary(instance)
    columns = {**values, **food, **sources}
    days = sorted({d for c in columns.values() for d in c}, reverse=True)
    daily = [["Date", *columns]] + [[d, *(_round(c.get(d)) for c in columns.values())] for d in days]

    first = list(Weekday).index(Weekday(week_start))
    weeks: dict[date, list[date]] = defaultdict(list)
    for d in days:
        weeks[d - timedelta(days=(d.weekday() - first) % 7)].append(d)
    averaged = {k: c for k, c in {**values, **food}.items() if k != EXCESS}
    head = ["Week start", "Week end", "Days with data", "Days with food diary", "Days with steps", "Total drinks (est.)",
            *(f"Avg {k}" for k in averaged)]
    weekly: list[list[Any]] = [head]
    for start, in_week in sorted(weeks.items(), reverse=True):
        logged = [d for d in in_week if any(d in c for c in food.values())]
        weekly.append([start, start + timedelta(days=6), len(in_week), len(logged), sum(d in steps for d in in_week),
                       _round(sum(food.get(DRINKS, {}).get(d, 0.0) for d in in_week)) if DRINKS in food else None,
                       *(_round(fmean(v)) if (v := [c[d] for d in in_week if d in c]) else None for c in averaged.values())])

    workouts: list[list[Any]] = [["Date", "Start", "End", "Activity", "Duration (min)", "Active energy (kcal)", "Distance (km)",
                 "Avg heart rate (bpm)", "Source"]]
    for w in reversed(wearables.workout_rows(wearables.store_dir(instance))):
        start, end = datetime.fromisoformat(w["start"]), datetime.fromisoformat(w["end"]) if w.get("end") else None
        workouts.append([start.date(), start, end, w["activity"], *(_number(w.get(k)) for k in (
            "duration_min", "energy_kcal", "distance_km", "avg_hr")), w["source"].replace("/", " · ")])
    day = Weekday(week_start).name.capitalize()
    return {"Daily Tracker": daily, f"Weekly Trends ({day}-Start)": weekly, "Recent Workouts": workouts}


def _number(text: str | None) -> float | None:
    try:
        return float(text) if text not in (None, "") else None
    except ValueError:
        return None
