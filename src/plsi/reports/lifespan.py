"""`plsi lifespan`: the user's expected total lifespan, month by month, over everything PLSI holds.

Code gathers and keeps, Nostradamus judges (`nostradamus/lifespan`). `inputs` hands over each closed month not yet
judged (newest first, at most LIFESPAN_BATCH_MONTHS): the month's mean of every daily measure and food diary total, the results dated in
it, and the newest result of each test before the oldest of those months. Nostradamus runs `plsi calc survival` with
its cited hazard ratios (the model, one input) and records, per month, its final number: the years above or below an
average person of the same age, sex and country, with a range and the factors behind it. `show` adds those years to
the average person's total lifespan at the user's age TODAY, so every month is read at one age and getting a year
older never moves the line. Kept in `<instance>/reports/lifespan.json`."""

from __future__ import annotations

from collections import defaultdict
from datetime import date
from operator import itemgetter
from pathlib import Path
from typing import Any

from pydantic import Field, model_validator

from plsi import clock, files
from plsi.errors import ValidationError
from plsi.life.models import Observation
from plsi.life.results import outside, title
from plsi.life.store import EventStore
from plsi.map.cohort import INDICATORS, LIFE_TABLES, outlived, present
from plsi.map.survival import WORLD, Table, average, bundled
from plsi.models import Model, parse
from plsi.paths import reports_dir
from plsi.report import Block
from plsi.reports.measures import measurements, month_of, monthly
from plsi.tuning import (LIFESPAN_BATCH_MONTHS, LIFESPAN_CHANGE_SAID_YEARS, LIFESPAN_FEW_MONTHS_YEARS,
                         LIFESPAN_JUDGED_SHOWN, LIFESPAN_MAX_FACTORS, LIFESPAN_MAX_YEARS, LIFESPAN_NOTE_YEARS,
                         WPP_MAX_AGE)
from plsi.vocab import BlockIcon, BlockType, LifespanSince, MeasureGroup, Sex

_MONTH = r"^\d{4}-(0[1-9]|1[0-2])$"
_GROUPS = (MeasureGroup.LAB, MeasureGroup.BODY)
SEX_TABLES = "WPP*_Life_Table_Complete_Medium_{sex}_*.csv*"  # one sex, single ages, every location


class Factor(Model):
    factor: str = Field(min_length=1)  # in plain words, with the month's value: "resting heart rate 72 bpm"
    years: float = Field(ge=-LIFESPAN_MAX_YEARS, le=LIFESPAN_MAX_YEARS)
    source: str = Field(min_length=1)  # pmid:, doi:, a base_rate reference or a state


class Month(Model):
    month: str = Field(pattern=_MONTH)
    years: float = Field(ge=-LIFESPAN_MAX_YEARS, le=LIFESPAN_MAX_YEARS)  # vs an average person of the same age and sex
    low: float
    high: float
    model_years: float = Field(ge=-LIFESPAN_MAX_YEARS, le=LIFESPAN_MAX_YEARS)  # `calc survival` years_vs_baseline
    factors: list[Factor] = Field(min_length=1, max_length=LIFESPAN_MAX_FACTORS)
    note: str | None = None  # why the final number differs from the model's

    @model_validator(mode="after")
    def _sane(self) -> Month:
        if not self.low <= self.years <= self.high:
            raise ValueError(f"{self.month}: low <= years <= high")
        if abs(self.years - self.model_years) > LIFESPAN_NOTE_YEARS and not self.note:
            raise ValueError(f"{self.month}: more than {LIFESPAN_NOTE_YEARS:g} year from the model: say why in note")
        return self


class Judged(Model):
    sex: Sex
    table: Table
    months: list[Month] = Field(min_length=1)


def _path(instance: str) -> Path:
    return reports_dir(instance) / "lifespan.json"


def _kept(instance: str) -> dict[str, Any]:
    path = _path(instance)
    return files.load_json_or(path, {"months": {}})


def _result(o: Observation) -> dict[str, Any]:
    return {"test": title(o), "value": o.value_quantity if o.value_quantity is not None else o.value_text,
            "unit": o.unit or "", "date": o.effective_at.date().isoformat(), "in_range": not outside(o)}


def _subject(instance: str) -> tuple[int | None, Sex, str | None]:
    s = EventStore(instance).subject
    age = clock.now().year - s.birth_year if s.birth_year else None
    return age, s.sex, s.country


def inputs(instance: str) -> dict[str, Any]:
    """`plsi lifespan inputs --instance N`: {age, sex, country (WLD, the World's table, when none is recorded),
    missing, life_table (the downloaded WPP file to give as `un_wpp.file`; None while the bundled snapshot covers the
    country), to_download (the WPP file patterns still missing from `<PLSI_HOME>/data/`), to_judge [{month, measures, results}],
    results_before, judged (the last LIFESPAN_JUDGED_SHOWN months kept), left (months still to judge after these)}."""
    age, sex, country = _subject(instance)
    this = month_of(clock.now().date())
    measures = monthly(instance)
    results: dict[str, list[Observation]] = defaultdict(list)
    for o in measurements(instance, _GROUPS):
        results[month_of(o.effective_at.date())].append(o)
    kept = _kept(instance)["months"]
    open_ = sorted((m for m in {*measures, *results} if m < this and m not in kept), reverse=True)
    batch = open_[:LIFESPAN_BATCH_MONTHS]
    before = {}
    for m in sorted(results):
        if batch and m < min(batch):
            before.update({title(o).lower(): _result(o) for o in results[m]})
    missing = [k for k, v in (("birth year", age), ("sex", sex in (Sex.F, Sex.M) or None)) if v is None]
    country = country or WORLD
    wanted = [INDICATORS, LIFE_TABLES]
    if sex in (Sex.F, Sex.M) and not bundled(country):
        wanted.append(SEX_TABLES.format(sex="Female" if sex == Sex.F else "Male"))
    found = {w: present(w) for w in wanted}
    table = found.get(wanted[-1]) if len(wanted) == 3 else None
    return {"age": age, "sex": sex, "country": country, "missing": missing,
            "life_table": None if table is None else str(table), "to_download": [w for w, f in found.items() if f is None],
            "to_judge": [{"month": m, "measures": measures.get(m, {}), "results": [_result(o) for o in results.get(m, [])]}
                         for m in batch],
            "results_before": sorted(before.values(), key=itemgetter("test")),
            "judged": [{"month": m, **kept[m]} for m in sorted(kept)[-LIFESPAN_JUDGED_SHOWN:]], "left": len(open_) - len(batch)}


def record(instance: str, file: str) -> dict[str, Any]:
    """`plsi lifespan record --instance N --file judged.json`: keep Nostradamus's months (a month given again is
    replaced); the life table and sex are kept for `show`."""
    judged = parse(Judged, files.load_json(file), "lifespan months")
    this = month_of(clock.now().date())
    if late := [m.month for m in judged.months if m.month >= this]:
        raise ValidationError(f"only closed months are judged: {', '.join(late)}", code="OPEN_MONTH")
    age = _subject(instance)[0]
    if age is None:
        raise ValidationError("record the person's birth year first", code="NO_BIRTH_YEAR")
    average(age, judged.sex, judged.table.model_dump(exclude_none=True))  # the table must be readable now
    kept = _kept(instance)
    kept["sex"], kept["table"] = judged.sex.value, judged.table.model_dump(exclude_none=True)
    for m in judged.months:
        kept["months"][m.month] = m.model_dump(exclude={"month"}, exclude_none=True) | {"judged_on": clock.now().date().isoformat()}
    files.atomic_write_json(_path(instance), kept, private=True)
    return {"path": str(_path(instance)), "months": len(kept["months"]), "recorded": [m.month for m in judged.months]}


def show(instance: str, year: int | None = None) -> dict[str, Any]:
    """`plsi lifespan show --instance N [--year Y]`: {birth_year, age, outlived (of the people born worldwide in the user's birth year,
    the share and number already dead: `plsi.map.cohort`), average (an average person's total lifespan at the user's
    age today), points [{month, total, low, high}] over every month judged, newest (the newest month, or with
    `--year` that year's newest) with `longer_than_pct` (the share of people the user's age, sex and country who die
    before its total) and `age_gap` (the years older (+) or younger (-) than their age the body ages like: the age
    at which an average person's years ahead match theirs), worldwide (the World's table stood in for a country),
    change {since, from, to, years, calendar_years, body_years (the biological years aged meanwhile: the calendar
    years plus the change in age_gap)}: the newest against the same month a year earlier, else against the first
    month judged; factors (the newest month's)}. Nothing judged: points [] and no change."""
    kept = _kept(instance)
    s = EventStore(instance).subject
    this_year = clock.now().year
    out: dict[str, Any] = {"outlived": outlived(s.birth_year, this_year) if s.birth_year and 0 < this_year - s.birth_year <= WPP_MAX_AGE else None,
                           "birth_year": s.birth_year, "points": [], "change": None}
    months = kept["months"]
    chosen = [m for m in months if year is None or m.startswith(f"{year}-")]
    if not chosen or not s.birth_year:
        return out
    age, sex = this_year - s.birth_year, Sex(kept["sex"])
    mean = average(age, sex, kept["table"])["total"]
    points = [{"month": m, "total": round(mean + v["years"], 1), "low": round(mean + v["low"], 1),
               "high": round(mean + v["high"], 1)} for m, v in sorted(months.items())]
    newest = next(p for p in points if p["month"] == max(chosen))
    latest = average(age, sex, kept["table"], until=newest["total"], years=months[newest["month"]]["years"])
    newest = {**newest, "longer_than_pct": latest["died_before_pct"], "age_gap": latest["age_gap"]}
    y, mo = map(int, newest["month"].split("-"))
    back = next((p for p in points if p["month"] == f"{y - 1}-{mo:02d}"), None)
    since, base = (LifespanSince.LAST_YEAR, back) if back else (LifespanSince.FIRST, points[0])
    change = None
    if base["month"] != newest["month"]:
        by, bm = map(int, base["month"].split("-"))
        calendar = round((y - by) + (mo - bm) / 12, 2)
        then = average(age, sex, kept["table"], years=months[base["month"]]["years"])["age_gap"]
        change = {"since": since.value, "from": base["month"], "to": newest["month"],
                  "years": round(newest["total"] - base["total"], 1), "calendar_years": calendar,
                  "body_years": round(calendar + latest["age_gap"] - then, 1)}
    worldwide = (kept["table"].get("un_wpp") or {}).get("country") == WORLD
    return {**out, "age": age, "average": round(mean, 1), "worldwide": worldwide, "points": points, "newest": newest, "change": change,
            "factors": months[newest["month"]]["factors"]}


def blocks(shown: dict[str, Any]) -> list[Block]:
    """The weekly report's lifespan blocks from `show`: a few plain sentences on the newest month, the past year and
    the people born in the user's year, then the line by month against an average person of their age today. Words
    about it come from the hub."""
    lines: list[str] = []
    if shown["points"]:
        newest, change, age = shown["newest"], shown["change"], shown["age"]
        lines.append(f"If you keep living as you did in {_named(newest['month'])}, you can expect to live to about "
                     f"{newest['total']:.0f}, probably somewhere between {newest['low']:.0f} and {newest['high']:.0f}. "
                     f"An average person your age lives to about {shown['average']:.0f}.")
        lines.append(f"That's longer than {newest['longer_than_pct']:.0f}% of people your age"
                     + (" worldwide." if shown.get("worldwide") else "."))
        if change and abs(change["years"]) >= LIFESPAN_CHANGE_SAID_YEARS:
            lines.append(f"It's {_years(change['years'])} {'more' if change['years'] > 0 else 'less'} than you could "
                         f"expect in {_named(change['from'])}.")
        elif change:
            lines.append(f"That's about the same as in {_named(change['from'])}.")
        body = round(age + newest["age_gap"])
        lines.append(f"Your body is aging like a {body}-year-old's. You are {age}." if body != age
                     else f"Your body is aging like a {age}-year-old's, the same as your age.")
        if change:
            calendar, aged = round(change["calendar_years"]), round(change["body_years"])
            span = "Over the past year" if change["since"] == LifespanSince.LAST_YEAR else f"Since {_named(change['from'])}"
            if aged != calendar:
                lines.append(f"{span}, your body aged about {aged} year{'s' if aged != 1 else ''} instead of "
                             f"{calendar}. You {'lost' if aged > calendar else 'gained'} {abs(aged - calendar)} "
                             f"biological year{'s' if abs(aged - calendar) > 1 else ''}.")
    if (o := shown["outlived"]) and o["outlived"] and o["born"]:
        alive = round(100 - o["outlived_pct"])
        lines.append(f"About {o['born'] / 1e6:.0f} million people were born worldwide in {shown['birth_year']}. "
                     f"{alive}% of them are still alive, and you're one of them.")
    if not lines:
        return []
    if shown["points"]:
        lines.append("These are estimates for people who live like you, not a forecast of your own life.")
    out = [Block(type=BlockType.MARKDOWN, title="Your lifespan", icon=BlockIcon.TREND,
                 data={"text": "\n\n".join(lines)})]
    if shown["points"]:
        line = [{"name": "Expected lifespan: you", "unit": "years",
                 "points": [{"t": f"{p['month']}-01", "v": p["total"]} for p in shown["points"]]},
                {"name": "Expected lifespan: an average person your age", "unit": "years",
                 "points": [{"t": f"{p['month']}-01", "v": shown["average"]} for p in shown["points"]]}]
        out.append(Block(type=BlockType.TIMESERIES, title="How long you can expect to live, month by month",
                         icon=BlockIcon.TREND, data={"series": line}))
    return out


def _years(n: float) -> str:
    """A span in words a person would say: "about a year", "about 3 years", "a few months"."""
    n = abs(n)
    if n < LIFESPAN_FEW_MONTHS_YEARS:
        return "a few months"
    whole = round(n)
    return "about a year" if whole == 1 else f"about {whole} years"


def _named(month: str) -> str:
    return f"{date.fromisoformat(month + '-01'):%B %Y}"
