"""`plsi markers`: where each lab result is likely to stand today and in a year, from its last measurement and how
the person has lived since. Nostradamus projects (`nostradamus/markers`), code keeps the projections and compares
them with each test's printed range, so the weekly report can point at results that are probably out of range now,
or heading there within a year, before anyone measures them again.

`inputs` hands over each test with a printed range, measured in the last MARKERS_MAX_AGE_DAYS, whose projection
is missing, older than MARKERS_REFRESH_DAYS or older than its newest result: its last MARKERS_HISTORY results and
range, with the months of daily life (`measures.monthly`) since MARKERS_LIFE_MONTHS before its newest result. Kept in `<instance>/reports/markers.json`."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path
from typing import Any

from pydantic import Field, model_validator

from plsi import clock, files
from plsi.errors import ValidationError
from plsi.life.models import Observation
from plsi.life.results import beyond, title
from plsi.models import Model, parse
from plsi.paths import reports_dir
from plsi.report import Block, series_name, table
from plsi.reports.measures import measurements, monthly
from plsi.tuning import (MARKERS_AHEAD_DAYS, MARKERS_HISTORY, MARKERS_LIFE_MONTHS, MARKERS_MAX_AGE_DAYS,
                         MARKERS_REFRESH_DAYS)
from plsi.vocab import AlertLevel, BlockIcon, BlockType, MarkerOutlook

_WORDS = {MarkerOutlook.OUT_NOW: "probably out of range now", MarkerOutlook.OUT_WITHIN_YEAR: "likely out of range within a year",
          MarkerOutlook.MAY_LEAVE: "might go out of range", MarkerOutlook.IN_RANGE: "expected in range"}
_LEVEL = {MarkerOutlook.OUT_NOW: AlertLevel.HIGH, MarkerOutlook.OUT_WITHIN_YEAR: AlertLevel.WATCH,
          MarkerOutlook.MAY_LEAVE: AlertLevel.WATCH}


class Point(Model):
    expected: float
    low: float
    high: float

    @model_validator(mode="after")
    def _ordered(self) -> Point:
        if not self.low <= self.expected <= self.high:
            raise ValueError("low <= expected <= high")
        return self


class Projection(Model):
    test: str = Field(min_length=1)  # as `inputs` names it
    unit: str  # the newest result's unit
    now: Point
    in_a_year: Point
    basis: str = Field(min_length=1)  # in plain words: what the projection rests on


class Projections(Model):
    projections: list[Projection] = Field(min_length=1)


def _path(instance: str) -> Path:
    return reports_dir(instance) / "markers.json"


def _kept(instance: str) -> dict[str, Any]:
    path = _path(instance)
    return files.load_json_or(path, {})


def _tests(instance: str) -> dict[str, list[Observation]]:
    """Each lab test with a number and a printed range on its newest result, measured in the last
    MARKERS_MAX_AGE_DAYS: its results, oldest first."""
    by: dict[str, list[Observation]] = defaultdict(list)
    for o in measurements(instance):
        if o.value_quantity is not None:
            by[title(o)].append(o)
    since = clock.now().date() - timedelta(days=MARKERS_MAX_AGE_DAYS)
    return {t: rows for t, rows in by.items() if (rows[-1].ref_low is not None or rows[-1].ref_high is not None)
            and rows[-1].effective_at.date() >= since}


def _range(o: Observation) -> dict[str, float | None]:
    return {"low": o.ref_low, "high": o.ref_high}


def inputs(instance: str) -> dict[str, Any]:
    """`plsi markers inputs --instance N`: {to_project [{test, unit, range, results [{date, value}]}], life (month ->
    measures since the earliest of them), kept (how many projections are current)}."""
    today = clock.now().date()
    kept = _kept(instance)
    due = []
    for name, rows in sorted(_tests(instance).items()):
        last = rows[-1]
        k = kept.get(name.lower())
        if k and k["last_result"] >= last.effective_at.date().isoformat() \
                and date.fromisoformat(k["as_of"]) > today - timedelta(days=MARKERS_REFRESH_DAYS):
            continue
        due.append({"test": name, "unit": last.unit or "", "range": _range(last),
                    "results": [{"date": o.effective_at.date().isoformat(), "value": o.value_quantity}
                                for o in rows[-MARKERS_HISTORY:] if o.unit == last.unit]})
    start = min((d["results"][-1]["date"] for d in due), default=today.isoformat())
    first = date.fromisoformat(start)
    back = first.year * 12 + first.month - 1 - MARKERS_LIFE_MONTHS
    since = f"{back // 12}-{back % 12 + 1:02d}"
    life = {m: v for m, v in sorted(monthly(instance).items()) if m >= since}
    return {"as_of": today.isoformat(), "to_project": due, "life": life if due else {}, "kept": len(kept)}


def record(instance: str, file: str) -> dict[str, Any]:
    """`plsi markers record --instance N --file projections.json`: keep Nostradamus's projections, each for a test
    `inputs` named, in its newest result's unit."""
    got = parse(Projections, files.load_json(file), "marker projections")
    tests = {name.lower(): rows for name, rows in _tests(instance).items()}
    kept = _kept(instance)
    for p in got.projections:
        rows = tests.get(p.test.lower())
        if rows is None:
            raise ValidationError(f"no lab test named {p.test!r} with a printed range", code="UNKNOWN_TEST",
                                  hint="name it as `plsi markers inputs` does")
        if p.unit != (rows[-1].unit or ""):
            raise ValidationError(f"{p.test}: project in {rows[-1].unit!r}, the unit of its newest result", code="BAD_UNIT")
        kept[p.test.lower()] = p.model_dump() | {"last_result": rows[-1].effective_at.date().isoformat(),
                                                 "as_of": clock.now().date().isoformat()}
    files.atomic_write_json(_path(instance), kept, private=True)
    return {"path": str(_path(instance)), "kept": len(kept), "recorded": [p.test for p in got.projections]}


def _outlook(p: dict[str, Any], low: float | None, high: float | None) -> MarkerOutlook:
    if beyond(p["now"]["expected"], low, high):
        return MarkerOutlook.OUT_NOW
    if beyond(p["in_a_year"]["expected"], low, high):
        return MarkerOutlook.OUT_WITHIN_YEAR
    if any(beyond(p[k][b], low, high) for k in ("now", "in_a_year") for b in ("low", "high")):
        return MarkerOutlook.MAY_LEAVE
    return MarkerOutlook.IN_RANGE


def show(instance: str) -> dict[str, Any]:
    """`plsi markers show --instance N`: per kept projection still current (no newer result since): the test, its
    last result, range, the projection and its `outlook` (MarkerOutlook), the flagged ones first."""
    kept = _kept(instance)
    out = []
    for name, rows in _tests(instance).items():
        k, last = kept.get(name.lower()), rows[-1]
        if not k or k["last_result"] < last.effective_at.date().isoformat():
            continue
        outlook = _outlook(k, last.ref_low, last.ref_high)
        out.append({"test": name, "unit": last.unit or "", "range": _range(last), "outlook": outlook.value,
                    "last": {"date": last.effective_at.date().isoformat(), "value": last.value_quantity},
                    "now": k["now"], "in_a_year": k["in_a_year"], "basis": k["basis"], "as_of": k["as_of"],
                    "history": [{"t": o.effective_at.date().isoformat(), "v": o.value_quantity} for o in rows if o.unit == last.unit]})
    return {"markers": sorted(out, key=_shown_order)}


def _shown_order(m: dict[str, Any]) -> tuple[int, str]:
    """Out now first, then out within a year, then may leave; by test within each."""
    return list(MarkerOutlook).index(MarkerOutlook(m["outlook"])), m["test"]


def _num(v: float) -> str:
    """Rounded as a lab prints it: 3 significant figures, at most 2 decimals."""
    return f"{round(float(f'{v:.3g}'), 2):g}"


def _guess(p: dict[str, float]) -> str:
    """A projection said as a guess: 2 significant figures, since it is one."""
    two = [f"{float(f'{p[k]:.2g}'):g}" for k in ("expected", "low", "high")]
    return f"about {two[0]} ({two[1]} to {two[2]})"


def _with(value: str, unit: str) -> str:
    return value if unit in ("", "ratio") else f"{value}{unit}" if unit == "%" else f"{value} {unit}"


def _normal(low: float | None, high: float | None, unit: str) -> str:
    if low is not None and high is not None and low != 0:  # "0 to 40 U/L" reads as "under 40 U/L"
        return f"{_num(low)} to {_with(_num(high), unit)}"
    return f"under {_with(_num(high), unit)}" if high is not None else f"over {_with(_num(low or 0), unit)}"


def blocks(shown: dict[str, Any]) -> list[Block]:
    """The weekly report's blocks: the flagged results in a table, then the ones out of range now or within a year
    with their results and projection to today and a year ahead drawn against the range."""
    flagged = [m for m in shown["markers"] if m["outlook"] != MarkerOutlook.IN_RANGE]
    if not flagged:
        return []
    rows = []
    for m in flagged:
        r, u = m["range"], m["unit"]
        rows.append([m["test"], f"{_with(_num(m['last']['value']), u)} in {date.fromisoformat(m['last']['date']):%B %Y}",
                     _guess(m["now"]), _guess(m["in_a_year"]), _normal(r["low"], r["high"], u),
                     {"text": _WORDS[MarkerOutlook(m["outlook"])], "level": _LEVEL[MarkerOutlook(m["outlook"])].value}])
    series = []
    for m in (m for m in flagged if m["outlook"] != MarkerOutlook.MAY_LEAVE):
        ref = {"ref_low": m["range"]["low"], "ref_high": m["range"]["high"]}
        today, year = date.fromisoformat(m["as_of"]), date.fromisoformat(m["as_of"]) + timedelta(days=MARKERS_AHEAD_DAYS)
        series.append({"name": series_name(m["test"]), "unit": m["unit"],
                       "points": [{**p, **{k: v for k, v in ref.items() if v is not None}} for p in m["history"]],
                       "predictions": [{"t": m["last"]["date"], "expected": m["last"]["value"], "low": m["last"]["value"], "high": m["last"]["value"]},
                                       {"t": today.isoformat(), **m["now"]}, {"t": year.isoformat(), **m["in_a_year"]}]})
    return [table("Results worth rechecking", ["Test", "Last result", "Our guess for today", "Our guess for a year from now", "Normal range", "What it means"],
                  rows, BlockIcon.LAB),
            *([Block(type=BlockType.TIMESERIES, title="Where these results seem to be heading", icon=BlockIcon.LAB,
                     data={"series": series})] if series else [])]
