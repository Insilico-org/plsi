"""`plsi workbook`: the record as one spreadsheet to take to a doctor's visit, rewritten whenever it is run.

Sheets: About (what it holds and the newest day of each source); For your doctor (the hub's questions); Timeline
(every entry by date); Lab Results and Lab Trends; Body Composition and Body Comp Trends (body measures and the
`body_composition` map's); Documents (each document with the entries recorded the same day); Medications;
Conditions; and the daily-habit sheets of `plsi.reports.tracker`. With a base workbook (the user's own), these sheets
replace its sheets of the same name or are added after them; its other sheets stay as they are.

The questions, the week's first day and the sheets chosen (once the run checks them) are kept in `<instance>/reports/workbook.json`, the base
as `workbook-base.xlsx`, and used again when not given. Written to `<instance>/reports/health-record.xlsx`,
owner-only."""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date
from operator import attrgetter
from typing import Any

from plsi import clock, files
from plsi.errors import ValidationError
from plsi.life import meals, wearables
from plsi.life.models import Observation
from plsi.life.results import day, group, outside, ref_range, title, value
from plsi.life.store import EventStore
from plsi.paths import reports_dir
from plsi.reports import tracker, xlsx
from plsi.reports.measures import measured_group, measurements
from plsi.tuning import WORKBOOK_MAX_BYTES
from plsi.vocab import EventType, MeasureGroup, ObservationKind, Weekday

SETTINGS, BASE = "workbook.json", "workbook-base.xlsx"
LISTED = {"Medications": (ObservationKind.MEDICATION, ObservationKind.INTERVENTION),
          "Conditions": (ObservationKind.CONDITION, ObservationKind.ALLERGY)}
DOCUMENTS = (ObservationKind.ARTIFACT, ObservationKind.NOTE)


def _cell(o: Observation) -> Any:
    """A plain number stays a number in the spreadsheet; '<0.5', text and yes/no as written."""
    return o.value_quantity if o.value_quantity is not None and not o.value_comparator else value(o)


def _results(rows: list[Observation], when: str, what: str) -> tuple[list[list[Any]], list[list[Any]]]:
    """A results sheet (newest first) and its trends (one row per test and unit, one column per date)."""
    table: list[list[Any]] = [[when, what, "Result", "Unit", "Reference range", "Flag", "Specimen", "Source"]]
    for o in reversed(rows):
        flag = o.flag.value if o.flag else ("outside range" if outside(o) else "")
        table.append([o.effective_at.date(), title(o), _cell(o), o.unit or "", ref_range(o), flag, o.specimen or "",
                      o.origin.kind.value.replace("_", " ")])
    by: dict[tuple[str, str], dict[date, Any]] = defaultdict(dict)
    for o in rows:
        if o.value_quantity is not None:
            by[(title(o), o.unit or "")][o.effective_at.date()] = o.value_quantity
    dates = sorted({d for v in by.values() for d in v})
    return table, [[what, "Unit", *dates]] + [[n, u, *(v.get(d) for d in dates)] for (n, u), v in sorted(by.items())]


def _record(instance: str, measured: list[Observation]) -> dict[str, list[list[Any]]]:
    obs = [e.payload for e in EventStore(instance).events(EventType.OBSERVATION)]
    is_body = [g == MeasureGroup.BODY for g in measured_group(instance, measured)]
    labs, lab_trends = _results([o for o, b in zip(measured, is_body, strict=True) if not b], "Collection date", "Test")
    comp, comp_trends = _results([o for o, b in zip(measured, is_body, strict=True) if b], "Test date", "Measure")
    newest = sorted(obs, key=attrgetter("effective_at"), reverse=True)
    timeline = [["Date", "Category", "Item", "Summary", "Flagged"]] + [
        [o.effective_at.date(), group(o).replace("_", " "), title(o),
         " ".join(x for x in (value(o), o.unit or "", o.dose or "", o.clinical_status.value if o.clinical_status else "") if x),
         "outside range" if o.kind == ObservationKind.MEASUREMENT and outside(o) else ""] for o in newest]
    per_day = Counter(o.effective_at.date() for o in obs if o.kind not in DOCUMENTS)
    documents = [["Date", "Document", "Kind", "Entries the same day"]] + [
        [o.effective_at.date(), o.original_text, o.kind.value, per_day[o.effective_at.date()]]
        for o in newest if o.kind in DOCUMENTS]
    listed = {name: [["From", "Until", "What", "Kind", "Dose", "Status"]] + [
        [o.effective_at.date(), day(o.effective_end), o.original_text, o.kind.value, o.dose or "",
         o.clinical_status.value if o.clinical_status else ""] for o in newest if o.kind in kinds]
        for name, kinds in LISTED.items()}
    return {"Timeline": timeline, "Lab Results": labs, "Lab Trends": lab_trends, "Body Composition": comp,
            "Body Comp Trends": comp_trends, "Documents": documents, **listed}


def _about(instance: str, today: date, measured: list[Observation]) -> list[list[Any]]:
    """What the file is, and the newest day of each source."""
    newest: list[list[Any]] = [[f"Tracker {s.replace('/', ' · ')}", max(days)]
                               for s, days in sorted(wearables.tracked_days(instance).items())]
    if eaten := [m["eaten_on"] for m in meals.show(instance)["meals"]]:
        newest.append(["Food diary", date.fromisoformat(max(eaten))])
    if measured:
        newest.append(["Lab and body results", measured[-1].effective_at.date()])
    return [["Your health record", ""], [f"Updated {today:%d %b %Y}", ""],
            [("You may take this file to your next doctor visit: it puts your results, medicines and daily habits in "
              "one place for a more productive talk about your health."), ""],
            [("It holds only what you shared with PLSI. Ranges and flags are as printed on your reports; the drinks "
              "are an estimate from the food diary."), ""], ["", ""], ["Source", "Newest day"], *newest]


def _settings(instance: str, given: dict[str, Any]) -> dict[str, Any]:
    """The last run's settings with the given ones on top."""
    path = reports_dir(instance) / SETTINGS
    kept = files.load_json_or(path, {})
    return {"questions": [], "week_start": Weekday.MON.value, "sheets": None, **kept,
            **{k: v for k, v in given.items() if v is not None}}


def _questions(file: str | None) -> list[dict[str, str]] | None:
    if file is None:
        return None
    doc = files.load_json(file)
    if not isinstance(doc, list) or not all(isinstance(q, dict) and isinstance(q.get("question"), str) for q in doc):
        raise ValidationError("--questions is a JSON list of {question, why?}", code="BAD_JSON",
                              hint='[{"question": "Is my LDL worth treating?", "why": "it rose three times in a row"}]')
    return [{"question": q["question"], "why": str(q.get("why") or "")} for q in doc]


def _base(instance: str, base: str | None) -> tuple[bytes, list[str]] | None:
    """The user's own workbook and its sheet names: a new one is checked and kept; else the kept one, if any."""
    kept = reports_dir(instance) / BASE
    if base is None and not kept.is_file():
        return None
    data = kept.read_bytes() if base is None else files.read_input_bytes(base)
    try:
        names = xlsx.check(data, WORKBOOK_MAX_BYTES)
    except ValueError as e:
        raise ValidationError(f"--base is not a workbook PLSI can write into: {e}", code="BAD_WORKBOOK",
                              hint="save it from Excel or Numbers as .xlsx") from None
    if base is not None:
        files.atomic_write_bytes(kept, data, private=True)
    return data, names


def workbook(instance: str, questions: str | None = None, base: str | None = None, week_start: str | None = None,
             sheets: str | None = None) -> dict[str, Any]:
    """`plsi workbook --instance N [--questions F] [--base XLSX] [--week-start mon..sun] [--sheets A,B]`: F is a JSON
    list of {question, why?} for the doctor. Into the user's own workbook PLSI writes only the sheets it does not
    have, never one of theirs, unless `--sheets` names it ('' goes back to that). Returns {path, base (whether the
    user's workbook is kept around them), sheets: {name: rows below the header}}."""
    today = clock.now().date()
    chosen = [s.strip() for s in sheets.split(",") if s.strip()] if sheets is not None else None
    settings = _settings(instance, {"questions": _questions(questions), "week_start": week_start and Weekday(week_start).value,
                                    "sheets": chosen})
    measured = measurements(instance, (MeasureGroup.LAB, MeasureGroup.BODY))
    built = {"About": _about(instance, today, measured),
             "For your doctor": [["Question", "Why it matters"], *([q["question"], q["why"]] for q in settings["questions"])],
             **_record(instance, measured), **tracker.sheets(instance, settings["week_start"])}
    if settings["sheets"]:
        if unknown := [s for s in settings["sheets"] if s not in built]:
            raise ValidationError(f"no sheet named {', '.join(unknown)}", code="BAD_SHEETS", hint=", ".join(built))
        built = {k: v for k, v in built.items() if k in settings["sheets"]}
    files.atomic_write_json(reports_dir(instance) / SETTINGS, settings, private=True)
    own = _base(instance, base)
    if own and not settings["sheets"]:
        built = {k: v for k, v in built.items() if k not in own[1]}
    path = reports_dir(instance) / "health-record.xlsx"
    files.atomic_write_bytes(path, xlsx.merge(own[0], built) if own else xlsx.build(built), private=True)
    return {"path": str(path), "base": own is not None, "sheets": {name: len(rows) - 1 for name, rows in built.items()}}
