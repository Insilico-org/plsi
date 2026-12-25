"""The lasting wearable store of an instance, `<instance>/wearables/`: `daily.csv` (the daily.csv columns, each
source `<app>/<kind>`) and `primary.json` (per metric the ONE source its months are made from).

`plsi wearables keep` adds a pull's daily rows, `primary` sets a metric's source, `status` says per metric and source
the last day and which sources stopped syncing, and `months` makes closed months from the store's primary sources.
A work folder or a device server can be rebuilt without losing a day already kept. The files are private and no
Mothership package reads them (a package is built from states and events only)."""

from __future__ import annotations

import os
import re
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path
from statistics import fmean
from typing import Any

from plsi import clock, files, paths
from plsi.errors import NotFound, UsageError, ValidationError
from plsi.life import daily
from plsi.tuning import MONTH_MIN_DAYS, STALE_DAYS, USUAL_DAYS
from plsi.vocab import BY_HAND_KINDS

KEEP_HINT = "plsi wearables keep --instance <instance> --daily <daily.csv> --app <app>"

Key = tuple[str, str, str]  # date, metric, source
_NUMBERED = re.compile(r"-\d+$")  # a kind's number when one kind has several apps ('watch-2')


def store_dir(instance: str) -> Path:
    return paths.instance_dir(instance) / "wearables"


def stored_source(app: str, label: str) -> str:
    """A pull's source label (a DeviceKind, numbered 'watch-2' when one kind has several apps) as stored."""
    return f"{app}/{label}"


def kind(source: str) -> str:
    """A stored source (`stored_source`) -> its kind."""
    return _NUMBERED.sub("", source.partition("/")[2] or source)


def _read(path: Path, app: str | None = None) -> dict[Key, list[tuple[str, str]]]:
    """(date, metric, source) -> [(value, unit)] in file order. With `app`, a pull's file: each source is a kind and
    is kept as `<app>/<kind>`."""
    out: dict[Key, list[tuple[str, str]]] = defaultdict(list)
    if not path.is_file():
        return out
    for line, row in enumerate(daily.read_rows(path), start=2):
        src, metric = (row.get("source") or "").strip(), (row.get("metric") or "").strip()
        try:
            day = date.fromisoformat(row.get("date") or "").isoformat()
        except ValueError:
            day = None
        if day is None or not metric or not src or daily.number(row.get("value") or "") is None \
                or (app is not None and "/" in src):
            raise ValidationError(f"{path.name} line {line} is not a daily row", code="BAD_ROW",
                                  hint="columns " + ",".join(daily.COLUMNS) + "; an ISO date, a number, the source a kind")
        out[(day, metric, stored_source(app, src) if app else src)].append(
            (row["value"].strip(), (row.get("unit") or "").strip()))  # several readings of a day stay several
    return out


def _write(path: Path, rows: dict[Key, list[tuple[str, str]]]) -> None:
    daily.write_rows(path, daily.COLUMNS, ({"date": d, "metric": m, "value": v, "unit": u, "source": s}
                                           for (d, m, s), values in sorted(rows.items()) for v, u in values))


def _primary(folder: Path) -> dict[str, str]:
    path = folder / "primary.json"
    return files.load_json(path) if path.is_file() else {}


def _open(instance: str) -> Path:
    folder = store_dir(instance)
    folder.mkdir(mode=0o700, exist_ok=True)
    os.chmod(folder, 0o700)
    return folder


def keep(instance: str, daily_file: str, app: str) -> dict[str, Any]:
    """Add a pull's daily rows to the store. A day the pull carries replaces that day's rows of the same metric and
    source (a day still under way when it was last pulled is completed), so pulling it again changes nothing. Returns {store,
    added, replaced, unchanged (days per metric and source), rows (in the store), sources (first and last day of
    each source in this pull)}."""
    paths.validate_id(app, "app")
    src = Path(daily_file)
    if not src.is_file():
        raise NotFound(f"input file not found: {src.name}", code="FILE_NOT_FOUND")
    pulled = _read(src, app)
    folder = _open(instance)
    counts = {"added": 0, "replaced": 0, "unchanged": 0}
    with files.lock(folder):
        stored = _read(folder / "daily.csv")
        for key, values in pulled.items():
            counts["unchanged" if stored.get(key) == values else "replaced" if key in stored else "added"] += 1
            stored[key] = values
        _write(folder / "daily.csv", stored)
    sources: dict[str, dict[str, str]] = {}
    for day, _, source in sorted(pulled):
        sources.setdefault(source, {"first": day})["last"] = day
    return {"store": str(folder / "daily.csv"), **counts, "rows": sum(map(len, stored.values())), "sources": sources}


def primary(instance: str, metric: str, source: str) -> dict[str, Any]:
    """Set the ONE source a metric's months are made from. Returns {metric, source, previous (the source it
    replaces, or null: its recorded months are retracted by the import that records the new source's)}."""
    folder = store_dir(instance)
    if not (folder / "daily.csv").is_file():
        raise NotFound(f"no wearable days kept for {instance}", code="STORE_EMPTY", hint=KEEP_HINT)
    with files.lock(folder):
        kept = sorted({s for (_, m, s) in _read(folder / "daily.csv") if m == metric})
        if source not in kept:
            raise NotFound(f"no {metric} rows from {source!r} in the store", code="SOURCE_NOT_KEPT",
                           hint="kept for this metric: " + (", ".join(kept) or "none; plsi wearables keep first"))
        chosen = _primary(folder)
        previous = chosen.get(metric)
        chosen[metric] = source
        files.atomic_write_json(folder / "primary.json", chosen, private=True)
    return {"metric": metric, "source": source, "previous": previous}


def status(instance: str, today: date | None = None) -> dict[str, Any]:
    """Per metric its primary source and per source {first, last, days, last_value (the last day's, the mean of its
    readings), usual (the mean of its daily values in the USUAL_DAYS before the last day, or null)}; `stale`: each source not measured by hand (BY_HAND_KINDS)
    whose newest day of any metric is more than STALE_DAYS before `today` (default: today in UTC). Nothing kept yet
    gives no metrics and nothing stale, so the check-in has nothing to say."""
    today = today or clock.now().date()
    folder = store_dir(instance)
    by_series: dict[tuple[str, str], dict[str, float]] = defaultdict(dict)
    for (day, metric, src), values in _read(folder / "daily.csv").items():
        by_series[(metric, src)][day] = fmean(float(v) for v, _ in values)
    chosen = _primary(folder)
    metrics: dict[str, Any] = {}
    newest: dict[str, str] = {}
    for (metric, src), days in sorted(by_series.items()):
        last = max(days)
        since = (date.fromisoformat(last) - timedelta(days=USUAL_DAYS)).isoformat()
        before = [v for d, v in days.items() if since <= d < last]
        metrics.setdefault(metric, {"primary": chosen.get(metric), "sources": {}})["sources"][src] = {
            "first": min(days), "last": last, "days": len(days), "last_value": round(days[last], 4),
            "usual": round(fmean(before), 4) if before else None}
        newest[src] = max(newest.get(src, last), last)
    stale = [{"source": s, "last": d, "days_since": (today - date.fromisoformat(d)).days} for s, d in sorted(newest.items())
             if kind(s) not in BY_HAND_KINDS
             and (today - date.fromisoformat(d)).days > STALE_DAYS]
    return {"today": today.isoformat(), "stale_days": STALE_DAYS, "metrics": metrics, "stale": stale}


def months(metric: list[str], through: str, out: str, instance: str | None = None, daily_file: str | None = None,
           min_days: int = MONTH_MIN_DAYS) -> dict[str, Any]:
    """`plsi wearables months` from the instance store (its primary sources only) or from one daily.csv."""
    if (instance is None) == (daily_file is None):
        raise UsageError("give exactly one of --instance and --daily")
    if daily_file is not None:
        return daily.months(daily_file, metric, through, out, min_days)
    folder = store_dir(instance)
    if not (folder / "daily.csv").is_file():
        raise NotFound(f"no wearable days kept for {instance}", code="STORE_EMPTY", hint=KEEP_HINT)
    return daily.months(str(folder / "daily.csv"), metric, through, out, min_days, primary=_primary(folder))
