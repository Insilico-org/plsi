"""Apple Health: `plsi apple export`, an export ZIP -> daily rows (date, metric, value, unit, source); and the Grok
iPhone app's medications read -> observations (`plsi ingest --apple-medications`).

export.xml is streamed straight out of the ZIP (nothing is extracted, so no member path is ever written) and only
the record types a map uses are kept. One row per date, metric and source kind (watch, phone, cuff, scale or
other); device and account names never leave this module. Months are `plsi wearables months`, the primary source
per metric is the instance store's (`plsi.life.wearables`). No network calls.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
import zipfile
import zlib
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path
from typing import Any

from plsi.errors import NotFound, ValidationError
from plsi.files import sha256_file
from plsi.life.daily import COLUMNS, write_rows
from plsi.life.importers import Imported
from plsi.tuning import APPLE_WEEKDAYS_FROM
from plsi.vocab import (
    AppleDoseStatus,
    ClinicalStatus,
    DeviceKind,
    ObservationKind,
    OriginKind,
    Weekday,
)

SUMMED = {  # summed per calendar day: metric, unit
    "HKQuantityTypeIdentifierStepCount": ("steps", "/d"),
    "HKQuantityTypeIdentifierAppleExerciseTime": ("exercise_minutes", "min"),
}
AVERAGED = {  # mean per calendar day
    "HKQuantityTypeIdentifierRestingHeartRate": ("resting_heart_rate", "/min"),
    "HKQuantityTypeIdentifierHeartRateVariabilitySDNN": ("hrv_sdnn", "ms"),
}
READINGS = {  # one row per reading, unit as recorded
    "HKQuantityTypeIdentifierVO2Max": "vo2_max",
    "HKQuantityTypeIdentifierBodyMass": "weight",
    "HKQuantityTypeIdentifierBloodPressureSystolic": "bp_systolic",
    "HKQuantityTypeIdentifierBloodPressureDiastolic": "bp_diastolic",
}
SLEEP = "HKCategoryTypeIdentifierSleepAnalysis"
ASLEEP = {f"HKCategoryValueSleepAnalysis{v}" for v in ("Asleep", "AsleepCore", "AsleepDeep", "AsleepREM", "AsleepUnspecified")}
_DAY = re.compile(r"\d{4}-\d{2}-\d{2}$")
KIND_BY_TYPE = {  # an app that is neither the watch nor the phone, by what it records
    "HKQuantityTypeIdentifierBloodPressureSystolic": DeviceKind.CUFF,
    "HKQuantityTypeIdentifierBloodPressureDiastolic": DeviceKind.CUFF,
    "HKQuantityTypeIdentifierBodyMass": DeviceKind.SCALE,
}


def _time(raw: str | None) -> datetime | None:
    """Apple's '2024-01-15 22:30:00 +0400'; the day is the local one as written, never shifted."""
    try:
        return datetime.strptime(raw or "", "%Y-%m-%d %H:%M:%S %z")
    except ValueError:
        return None


def _source(rec: dict[str, str]) -> tuple[str, str]:
    """(app name, kind): the watch or the phone by the app and device names, else a cuff or scale by the record type."""
    text = f"{rec.get('sourceName', '')} {rec.get('device', '')}".lower()
    kind = (DeviceKind.WATCH if "watch" in text else DeviceKind.PHONE if "phone" in text
            else KIND_BY_TYPE.get(rec.get("type", ""), DeviceKind.OTHER))
    return rec.get("sourceName", ""), kind.value


def _member(zf: zipfile.ZipFile) -> str:
    names = [n for n in zf.namelist() if n.replace("\\", "/").rsplit("/", 1)[-1].casefold() == "export.xml"
             and not n.replace("\\", "/").startswith("__MACOSX/")]  # Export.xml in some exports; a Mac's resource forks
    if len(names) != 1:
        raise ValidationError("not an Apple Health export: the ZIP needs exactly one export.xml", code="APPLE_EXPORT_FORMAT",
                              hint="share the export.zip from Health -> profile -> Export All Health Data")
    return names[0]


def _merged_minutes(spans: list[tuple[datetime, datetime]]) -> float:
    total, end = 0.0, None
    for a, b in sorted(spans):
        if end is not None and a < end:
            a = end
        if b > a:
            total += (b - a).total_seconds()
            end = b if end is None else max(end, b)
    return total / 60


def daily_rows(zip_path: Path) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """(rows, counts of skipped record types). Every app is its own source, so two apps of one kind are never added
    together; sleep segments are merged per app and dated by wake-up day."""
    sums: dict[tuple[str, str, str, str], float] = defaultdict(float)
    means: dict[tuple[str, str, str, str], list[float]] = defaultdict(list)
    sleep: dict[tuple[str, tuple[str, str]], list[tuple[datetime, datetime]]] = defaultdict(list)
    readings: dict[tuple[str, str, str, str, tuple[str, str]], None] = {}  # blood pressure is listed twice (in its Correlation too)
    skipped: dict[str, int] = defaultdict(int)
    sources: set[tuple[str, str]] = set()  # (app name, kind); names never leave this function
    try:
        with zipfile.ZipFile(zip_path) as zf, zf.open(_member(zf)) as xml:
            root = None
            for event, el in ET.iterparse(xml, events=("start", "end")):
                if root is None:
                    root = el
                    if el.tag != "HealthData":
                        raise ValidationError("export.xml is not an Apple Health export", code="APPLE_EXPORT_FORMAT")
                if event == "start" or el.tag != "Record":
                    continue
                rec = dict(el.attrib)
                root.clear()  # keeps memory flat on multi-GB exports
                rtype, raw, src = rec.get("type", ""), rec.get("startDate", ""), _source(rec)
                if rtype == SLEEP:
                    start, end = _time(raw), _time(rec.get("endDate"))
                    if rec.get("value") not in ASLEEP:
                        skipped["sleep:" + rec.get("value", "").removeprefix("HKCategoryValueSleepAnalysis")] += 1
                    elif start and end and end > start:
                        sources.add(src)
                        sleep[(end.date().isoformat(), src)].append((start, end))
                    continue
                try:
                    value = float(rec.get("value", ""))
                except ValueError:
                    value = None
                day = raw[:10]  # the local day as written: no timestamp parse per record (exports run to millions)
                if not _DAY.match(day) or value is None or not (rtype in SUMMED or rtype in AVERAGED or rtype in READINGS):
                    skipped[rtype.removeprefix("HKQuantityTypeIdentifier") or "unknown"] += 1
                    continue
                sources.add(src)
                if rtype in SUMMED:
                    sums[(day, *SUMMED[rtype], src)] += value
                elif rtype in AVERAGED:
                    means[(day, *AVERAGED[rtype], src)].append(value)
                else:
                    readings[(raw, READINGS[rtype], rec.get("value", ""), rec.get("unit", ""), src)] = None
    except ET.ParseError as exc:
        raise ValidationError(f"export.xml is not valid XML: {exc}", code="APPLE_EXPORT_FORMAT") from None
    except (zipfile.BadZipFile, zlib.error, EOFError, RuntimeError, NotImplementedError, OSError) as exc:
        raise ValidationError(f"the ZIP cannot be read to the end: {exc}", code="APPLE_EXPORT_UNREADABLE",
                              hint="download or export it again; an encrypted ZIP is not supported") from None
    label = _labels(sources)
    rows = [{"date": t[:10], "metric": m, "value": float(v), "unit": u, "source": label[s]} for t, m, v, u, s in readings]
    rows += [{"date": d, "metric": m, "value": v, "unit": u, "source": label[s]} for (d, m, u, s), v in sums.items()]
    rows += [{"date": d, "metric": m, "value": sum(v) / len(v), "unit": u, "source": label[s]} for (d, m, u, s), v in means.items()]
    rows += [{"date": d, "metric": "sleep_duration", "value": _merged_minutes(sp), "unit": "min", "source": label[s]}
             for (d, s), sp in sleep.items()]
    rows.sort(key=lambda r: (r["date"], r["metric"], r["source"]))
    return rows, dict(skipped)


def _labels(sources: set[tuple[str, str]]) -> dict[tuple[str, str], str]:
    """(app name, kind) -> its kind, numbered ('watch-2') when one kind has several apps."""
    count: dict[str, int] = defaultdict(int)
    out = {}
    for src in sorted(sources):
        count[src[1]] += 1
        out[src] = src[1] if count[src[1]] == 1 else f"{src[1]}-{count[src[1]]}"
    return out


def export(file: str, out: str) -> dict[str, Any]:
    """Write the daily rows to `out` (CSV: date,metric,value,unit,source). Returns {out, sha256 (of the ZIP, for
    origin.file_sha256), rows, metrics (per metric the row count by source kind), first, last, skipped_types (the
    record types not read, names and counts only)}."""
    path = Path(file)
    if not path.is_file():
        raise NotFound(f"input file not found: {path.name}", code="FILE_NOT_FOUND")
    rows, skipped = daily_rows(path)
    sha = sha256_file(path)
    write_rows(Path(out), COLUMNS, ({**r, "value": f"{r['value']:.6g}"} for r in rows))
    metrics: dict[str, Counter[str]] = defaultdict(Counter)
    for r in rows:
        metrics[r["metric"]][r["source"]] += 1
    return {"out": out, "sha256": sha, "rows": len(rows), "metrics": {m: dict(k) for m, k in metrics.items()},
            "first": rows[0]["date"] if rows else None, "last": rows[-1]["date"] if rows else None, "skipped_types": skipped}


def _schedule(doses: list[dict[str, Any]], days: int) -> dict[str, Any] | None:
    """The weekdays and local times of a medication's scheduled doses (`scheduledAt`, a local time with its offset);
    weekdays only from a read of APPLE_WEEKDAYS_FROM days or more, every day when all seven appear."""
    due = []
    for d in doses:
        try:
            due.append(datetime.fromisoformat(d["scheduledAt"]))
        except (KeyError, TypeError, ValueError):
            continue
    if not due:
        return None
    seen = sorted({t.weekday() for t in due})
    weekdays = [list(Weekday)[n].value for n in seen] if days >= APPLE_WEEKDAYS_FROM and len(seen) < 7 else []
    return {"weekdays": weekdays, "times": sorted({t.strftime("%H:%M") for t in due})}


def _read_window(doc: Any) -> tuple[date, date]:
    try:
        return date.fromisoformat(doc["from"]), date.fromisoformat(doc["to"])
    except (TypeError, KeyError, ValueError):
        raise ValidationError("not an Apple Health medications read: `from` and `to` are YYYY-MM-DD dates",
                              code="NOT_APPLE_MEDICATIONS") from None


def _entries(doc: dict[str, Any], key: str) -> list[dict[str, Any]]:
    items = doc.get(key) or []
    if not isinstance(items, list) or not all(isinstance(i, dict) for i in items):
        raise ValidationError(f"not an Apple Health medications read: `{key}` is a list of objects",
                              code="NOT_APPLE_MEDICATIONS")
    return items


def medications(doc: Any, file_sha256: str) -> Imported:
    """The medications read ({from, to, timeZone, medications, medicationDoses}) -> one medication per shared item,
    active as of `to` (archived: stopped), its schedule from the scheduled doses; and per medication with logged
    doses one adherence item over the read (taken of scheduled, as logged: a dose not logged is not a dose missed).
    Doses point to their medication by name; Apple Health gives no strength."""
    start, end = _read_window(doc)
    doses: dict[str, list[dict[str, Any]]] = {}
    for d in _entries(doc, "medicationDoses"):
        doses.setdefault(str(d.get("medication") or ""), []).append(d)
    out = Imported()
    if "medications" in (doc.get("noData") or []):
        out.warnings.append("NO_MEDICATIONS: none shared with Grok Bot or none recorded in Apple Health")
    origin = {"kind": OriginKind.DEVICE.value, "file_sha256": file_sha256}
    for i, med in enumerate(_entries(doc, "medications")):
        name = str(med.get("name") or "").strip()
        mine = doses.pop(name, [])
        out.add(len(out.rows) + len(out.rejected), {
            "kind": ObservationKind.MEDICATION.value, "original_text": name, "value_bool": True,
            "schedule": _schedule(mine, (end - start).days + 1) if med.get("hasSchedule") else None,
            "effective_at": end.isoformat(), "origin": {**origin, "record_id": f"medications.{i}"},
            "clinical_status": (ClinicalStatus.STOPPED if med.get("archived") else ClinicalStatus.ACTIVE).value})
        if mine:
            status = [d.get("status") for d in mine]
            scheduled = sum(bool(d.get("scheduledAt")) for d in mine)
            out.add(len(out.rows) + len(out.rejected), {
                "kind": ObservationKind.INTERVENTION.value, "original_text": f"adherence: {name}",
                "effective_at": start.isoformat(), "effective_end": end.isoformat(),
                "origin": {**origin, "record_id": f"medicationDoses.{name}"[:128]},
                "value_text": f"{status.count(AppleDoseStatus.TAKEN)} of {scheduled} doses planned, as logged in "
                              f"Apple Health; skipped {status.count(AppleDoseStatus.SKIPPED)}"})
    out.warnings += [f"DOSES_WITHOUT_MEDICATION: {len(rows)} logged doses of an item not shared" for rows in doses.values()]
    return out
