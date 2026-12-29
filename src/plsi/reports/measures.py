"""The record readers every report shares: the daily measures as people say them, the food diary's day totals,
each month's means, and the lab and body measurements.

- `daily_measures`: the wearable store's measures (one source each) in the units people say (`shown`).
- `diary`: the meal log's day totals per nutrient, then the excess energy and the drinks it implies.
- `monthly`: month -> each daily measure's and diary total's {mean, days, unit}, months of MONTH_MIN_DAYS or more.
- `measurements`: active observations of the groups asked for (`measured_group`), oldest first."""

from __future__ import annotations

import re
from collections import defaultdict
from datetime import date, timedelta
from statistics import fmean
from typing import Any

from plsi.life import meals, wearables
from plsi.life.models import Observation
from plsi.life.results import group
from plsi.life.store import EventStore
from plsi.map import registry
from plsi.map.projection import accepts
from plsi.tuning import KCAL_PER_GRAM, KCAL_PER_STD_DRINK, MONTH_MIN_DAYS, SHOWN_IN_HOURS_MIN
from plsi.vocab import EventType, MeasureGroup

BODY_MAP = "body_composition"
ENERGY = "energy_intake"
EXCESS, DRINKS = "Excess kcal", "Est. std drinks"
_SHOWN_UNITS = {"/min": "bpm", "{beats}/min": "bpm", "count": "", "/d": ""}
_LABEL_TAIL = re.compile(r"\s*\([^)]*\)\s*$")

Table = dict[str, dict[date, Any]]  # column -> day -> value


def measure_label(metric: str, labels: dict[str, str]) -> str:
    """A map coordinate's label without its bracket ('Resting heart rate (calendar-month mean)' -> 'Resting heart
    rate'), else the name in words ('body_battery' -> 'Body battery')."""
    if metric in labels:
        return _LABEL_TAIL.sub("", labels[metric])
    text = metric.replace("_", " ").replace("-", " ").strip()
    return text[:1].upper() + text[1:]


def coordinate_labels(instance: str) -> dict[str, str]:
    return {c.id: c.label for m in registry.load_all(instance).values() for c in m.coordinates}


def shown(unit: str, days: dict[date, float]) -> tuple[str, dict[date, float]]:
    """A measure in the units people say: a long daily total in minutes (sleep) in hours, '/min' as bpm, counts with
    no unit."""
    if unit == "min" and days and fmean(days.values()) >= SHOWN_IN_HOURS_MIN:
        return "h", {d: v / 60 for d, v in days.items()}
    return _SHOWN_UNITS.get(unit, unit), days


def daily_measures(instance: str) -> dict[str, tuple[str, dict[date, float]]]:
    """The wearable store's measures (`wearables.series`, one source each), as `shown`."""
    return {metric: shown(unit, days) for metric, (unit, days, _) in wearables.series(instance).items()}


def _nutrient_column(nutrient: str) -> str:
    unit = "kcal" if nutrient == ENERGY else "g" if nutrient in KCAL_PER_GRAM else ""
    name = measure_label(nutrient, {})
    return f"{name} ({unit})" if unit else name


def diary(instance: str) -> Table:
    """The meal log's day totals per nutrient (energy first), then the excess energy (what protein, carbohydrate and
    fat do not account for) and the standard drinks it implies."""
    by: dict[str, dict[date, float]] = {}
    for meal in meals.show(instance)["meals"]:
        for nutrient, amount in (meal.get("nutrients") or {}).items():
            days = by.setdefault(nutrient, {})
            eaten = date.fromisoformat(meal["eaten_on"])
            days[eaten] = days.get(eaten, 0.0) + amount
    order = sorted(by, key=str)
    table: Table = {_nutrient_column(n): by[n] for n in ([ENERGY] if ENERGY in by else []) + [n for n in order if n != ENERGY]}
    excess = {d: max(0.0, e - sum(KCAL_PER_GRAM[n] * by[n][d] for n in KCAL_PER_GRAM))
              for d, e in by.get(ENERGY, {}).items() if all(d in by.get(n, {}) for n in KCAL_PER_GRAM)}
    if excess:
        table[EXCESS] = excess
        table[DRINKS] = {d: v / KCAL_PER_STD_DRINK for d, v in excess.items()}
    return table


def week_from(end: date) -> date:
    """The first day of the report's week, the seven days ending on `end`."""
    return end - timedelta(days=6)


def month_of(d: date) -> str:
    return f"{d.year}-{d.month:02d}"


def monthly(instance: str) -> dict[str, dict[str, dict[str, Any]]]:
    """Month -> each daily measure's and food diary total's {mean, days, unit} that month: how the person lived. A
    month with fewer than MONTH_MIN_DAYS days of a measure leaves it out (two days are no month's mean)."""
    names = coordinate_labels(instance)
    measures: dict[str, dict[str, Any]] = defaultdict(dict)
    daily = {measure_label(metric, names): (unit, days) for metric, (unit, days) in daily_measures(instance).items()}
    daily |= {label: ("", days) for label, days in diary(instance).items()}
    for label, (unit, days) in daily.items():
        by: dict[str, list[float]] = defaultdict(list)
        for d, v in days.items():
            by[month_of(d)].append(v)
        for m, values in by.items():
            if len(values) >= MONTH_MIN_DAYS:
                measures[m][label] = {"mean": round(fmean(values), 2), "days": len(values), "unit": unit}
    return measures


def measured_group(instance: str, obs: list[Observation]) -> list[str]:
    """Each observation's group (`results.group`), with what the `body_composition` map accepts counted as BODY
    even when its report printed a range (a body-composition scan is not a lab test)."""
    body_map = registry.load_all(instance).get(BODY_MAP)
    body = body_map.coordinates if body_map else []
    out = []
    for o in obs:
        g = group(o)
        out.append(MeasureGroup.BODY.value if g == MeasureGroup.LAB and any(accepts(c, o) for c in body) else g)
    return out


def measurements(instance: str, groups: tuple[MeasureGroup, ...] = (MeasureGroup.LAB,)) -> list[Observation]:
    """Active measurements of these groups (`measured_group`), oldest first."""
    obs = [e.payload for e in EventStore(instance).events(EventType.OBSERVATION)]
    picked = [o for o, g in zip(obs, measured_group(instance, obs), strict=True) if g in groups]
    return sorted(picked, key=_effective)


def _effective(o: Observation) -> Any:
    return o.effective_at
