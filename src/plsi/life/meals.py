"""`plsi meals`: a person's meal log beside the record, so a meal can be corrected or deleted, and the calendar-month
means of its reported nutrients for the `diet` map. Nutrients are named by the map's coordinate ids, per meal in the
map's unit without its per-day part. A computed meal (`plsi meals compute`: the user's portions and a food-composition
table) counts as a reported one; an estimated meal is advice only and never reaches the record."""

from __future__ import annotations

import calendar
import csv
from collections import defaultdict
from datetime import date
from pathlib import Path
from typing import Any

from pydantic import Field, field_validator, model_validator

from plsi import clock, files, paths
from plsi.errors import NotFound, ValidationError
from plsi.life.importers import CSV_COLUMNS
from plsi.life.loinc import shipped_coordinates
from plsi.models import Model, parse
from plsi.vocab import MealBasis, ObservationKind

DIET_MAP = "diet"
MEAN_MIN_DAYS = 15  # a month's mean needs this many fully reported days, as for wearable means
WHAT_MAX = 300
LOG = "meals.json"
RECORDED = (MealBasis.REPORTED, MealBasis.COMPUTED)  # an estimated meal is advice only


def _coordinates() -> dict[str, dict[str, Any]]:
    return {c["id"]: c for c in shipped_coordinates(DIET_MAP)}


class MealPortion(Model):
    """A portion the user gave, and the FoodData Central food its nutrients came from (`plsi meals compute`)."""

    fdc_id: int = Field(gt=0)
    food: str | None = Field(default=None, max_length=300)
    grams: float = Field(gt=0)
    as_said: str = Field(min_length=1, max_length=120)


class MealInput(Model):
    eaten_on: date
    what: str = Field(min_length=1, max_length=WHAT_MAX)
    nutrients: dict[str, float] = Field(default_factory=dict)
    basis: MealBasis = MealBasis.REPORTED
    portions: list[MealPortion] = []  # a computed meal's portions; none for another basis

    @model_validator(mode="after")
    def _computed_has_portions(self) -> MealInput:
        if (self.basis == MealBasis.COMPUTED) != bool(self.portions):
            raise ValueError("a computed meal lists its portions, and only a computed meal does")
        return self

    @field_validator("nutrients")
    @classmethod
    def _known(cls, value: dict[str, float]) -> dict[str, float]:
        unknown = sorted(set(value) - set(_coordinates()))
        if unknown:
            raise ValueError(f"not a {DIET_MAP} coordinate: {', '.join(unknown)}")
        if any(v < 0 for v in value.values()):
            raise ValueError("a nutrient amount is never negative")
        return value


def _path(instance: str) -> Path:
    return paths.instance_dir(instance) / LOG


def _read(instance: str) -> list[dict[str, Any]]:
    path = _path(instance)
    return files.load_json(path) if path.is_file() else []


def _find(meals: list[dict[str, Any]], meal_id: str) -> int:
    where = next((n for n, m in enumerate(meals) if m["id"] == meal_id), None)
    if where is None:
        raise NotFound(f"no meal {meal_id!r}", code="MEAL_NOT_FOUND", hint="plsi meals list --instance <instance>")
    return where


def _write(instance: str, meals: list[dict[str, Any]]) -> None:
    files.atomic_write_json(_path(instance), sorted(meals, key=lambda m: (m["eaten_on"], m["logged_at"])))


def add(instance: str, file: str) -> dict[str, Any]:
    """One meal, or a list of them (a food diary's day totals), checked whole before any is logged."""
    doc = files.load_json(file)
    stamp = clock.now().isoformat(timespec="seconds")
    new = [{**parse(MealInput, d, "meal").dump(), "id": paths.new_id("meal"), "logged_at": stamp}
           for d in (doc if isinstance(doc, list) else [doc])]
    with files.lock(paths.instance_dir(instance)):
        meals = _read(instance)
        _write(instance, [*meals, *new])
    return {"meal": new[0] if len(new) == 1 else None, "added": len(new), "meals": len(meals) + len(new)}


def show(instance: str, month: str | None = None) -> dict[str, Any]:
    meals = [m for m in _read(instance) if not month or m["eaten_on"].startswith(month)]
    return {"meals": meals, "days": len({m["eaten_on"] for m in meals})}


def edit(instance: str, meal_id: str, file: str) -> dict[str, Any]:
    """Replace the fields the file gives; the rest stay. The meal keeps its id."""
    changes = files.load_json(file)
    if not isinstance(changes, dict):
        raise ValidationError("the changes are one JSON object of meal fields", code="BAD_MEAL_CHANGES",
                              hint='{"nutrients": {"energy_intake": 350}}')
    with files.lock(paths.instance_dir(instance)):
        meals = _read(instance)
        n = _find(meals, meal_id)
        kept = {k: meals[n][k] for k in ("id", "logged_at")}
        fields = {k: v for k, v in meals[n].items() if k in MealInput.model_fields}
        meals[n] = {**parse(MealInput, {**fields, **changes}, "meal").dump(), **kept,
                    "edited_at": clock.now().isoformat(timespec="seconds")}
        _write(instance, meals)
    return {"meal": meals[n]}


def delete(instance: str, meal_id: str) -> dict[str, Any]:
    with files.lock(paths.instance_dir(instance)):
        meals = _read(instance)
        gone = meals.pop(_find(meals, meal_id))
        _write(instance, meals)
    return {"deleted": gone, "meals": len(meals)}


def _month(value: str) -> tuple[int, int]:
    try:
        first = date.fromisoformat(f"{value}-01")
    except ValueError:
        raise ValidationError(f"month {value!r} is not YYYY-MM", code="BAD_MONTH") from None
    if first >= clock.now().date().replace(day=1):
        raise ValidationError(f"{value} has not ended", code="MONTH_OPEN", hint="only a closed month is recorded")
    return first.year, first.month


def _daily(meals: list[dict[str, Any]], coordinate: str) -> dict[str, float]:
    """Day -> total of one nutrient, for days whose every meal reported it."""
    days: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for m in meals:
        days[m["eaten_on"]].append(m)
    return {day: sum(m["nutrients"][coordinate] for m in eaten) for day, eaten in days.items()
            if all(m["basis"] in RECORDED and coordinate in m["nutrients"] for m in eaten)}


def monthly(instance: str, month: str, out: str) -> dict[str, Any]:
    """The month's mean daily intake of each nutrient with at least MEAN_MIN_DAYS fully reported days, written as an
    ingest CSV at `out` for Data Processor (dated the month's last day); fewer days: skipped, never estimated."""
    year, number = _month(month)
    last = date(year, number, calendar.monthrange(year, number)[1]).isoformat()
    meals = show(instance, month)["meals"]
    rows, skipped = [], {}
    for cid, c in _coordinates().items():
        daily = _daily(meals, cid)
        if not c.get("accepts", {}).get("codes"):
            continue  # a coordinate with no code cannot be ingested
        if len(daily) < MEAN_MIN_DAYS:
            skipped[cid] = len(daily)
            continue
        code = c["accepts"]["codes"][0]
        name = c["label"].split(" (")[0]
        rows.append({"effective_at": last, "text": f"{name} (calendar-month mean of {len(daily)} logged days, {month})",
                     "value": round(sum(daily.values()) / len(daily), 1), "unit": c["unit"],
                     "code_system": code["system"], "code": code["code"], "kind": ObservationKind.MEASUREMENT.value})
    if rows:
        with Path(out).open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(rows)
    return {"month": month, "rows": rows, "csv": out if rows else None, "skipped_days": skipped,
            "min_days": MEAN_MIN_DAYS}
