"""Wearable exports as daily rows and closed calendar months, so no bot converts or averages them by hand.

`plsi wearables daily`: one or more CSV exports of one app (wide, a column per metric, or long, a metric column and
a value column) -> daily rows `date,metric,value,unit,source`, the same file `plsi apple export` writes. A reading that
repeats across exports (overlapping date ranges) counts once. Each metric says how its readings make a day.

`plsi wearables months`: daily rows -> one row per metric, source and closed calendar month with the days it rests
on; a month with fewer than MONTH_MIN_DAYS days (or the days asked) is listed as skipped, never averaged. How a month is
made is the caller's choice per metric (`wearables/import` step 3), never a default. Files are read line by line,
never whole."""

from __future__ import annotations

import calendar
import csv
import io
import math
from collections import defaultdict
from collections.abc import Iterable, Iterator
from datetime import date, datetime
from pathlib import Path
from statistics import fmean
from typing import Any

from plsi.errors import NotFound, ValidationError
from plsi.files import atomic_write_text, sha256_file
from plsi.tuning import MONTH_MIN_DAYS

COLUMNS = ["date", "metric", "value", "unit", "source"]
WORKOUT_COLUMNS = ["start", "end", "activity", "duration_min", "energy_kcal", "distance_km", "avg_hr", "source"]
PER_DAY = {"sum": sum, "mean": fmean, "max": max, "min": min, "last": lambda v: v[-1]}
MONTH_HOW = ("mean", "weekly", "weekly-days-at-least")


def write_rows(path: Path, columns: Iterable[str], rows: Iterable[dict[str, Any]]) -> None:
    """A private CSV with these columns, written atomically."""
    with io.StringIO() as buf:
        writer = csv.DictWriter(buf, list(columns), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
        atomic_write_text(path, buf.getvalue(), private=True)


def _spec(text: str) -> tuple[str, str, str, str]:
    """`<column or metric name>=<metric>,<unit>,<per-day>`."""
    key, sep, rest = text.partition("=")
    parts = [p.strip() for p in rest.split(",")]
    if not sep or not key.strip() or len(parts) != 3 or not parts[0] or parts[2] not in (*PER_DAY, "one"):
        raise ValidationError(f"--column {text!r}: write <name>=<metric>,<unit>,<per-day>, per-day one of "
                              f"{', '.join((*PER_DAY, 'one'))}", code="BAD_COLUMN")
    return key.strip(), parts[0], parts[1], parts[2]


def number(cell: str) -> float | None:
    try:
        value = float(cell) if cell.strip() else None  # never a decimal comma or a thousands separator guessed
    except ValueError:
        return None
    return value if value is not None and math.isfinite(value) else None


def _readings(path: Path, date_col: str, date_format: str, specs: dict[str, tuple[str, str, str]],
              long: tuple[str, str] | None, stats: dict[str, int]) -> Iterator[tuple[str, str, str, float]]:
    """(raw time, day, metric, value) of every reading in one export, read line by line."""
    with path.open(encoding="utf-8-sig", newline="") as fh:
        try:
            dialect: Any = csv.Sniffer().sniff(fh.read(4096), ",;\t")
        except csv.Error:  # one column, or nothing to tell by
            dialect = csv.excel
        fh.seek(0)
        reader = csv.DictReader(fh, dialect=dialect)
        header = reader.fieldnames or []
        need = [date_col, *(long or [k for k in specs])]
        if missing := [c for c in need if c not in header]:
            raise ValidationError(f"{path.name} has no column {', '.join(missing)}", code="BAD_COLUMN",
                                  hint="the columns are: " + ", ".join(header))
        for row in reader:
            raw = (row.get(date_col) or "").strip()
            try:
                day = datetime.strptime(raw, date_format).date().isoformat()
            except ValueError:
                stats["unparsed_dates"] += 1
                continue
            pairs = [(row.get(long[0], "").strip(), row.get(long[1], ""))] if long else [(k, row.get(k, "")) for k in specs]
            for key, cell in pairs:
                if key not in specs:
                    continue
                value = number(cell or "")
                if value is None:
                    stats["unreadable_values"] += bool((cell or "").strip())
                    continue
                yield raw, day, key, value


def daily(file: list[str], date_col: str, date_format: str, column: list[str], source: str, out: str,
          long: str | None = None) -> dict[str, Any]:
    """Write daily rows from the exports. `long` is "<metric column>,<value column>"; without it each `--column`
    names a column. Returns {out, sha256 per file, rows, metrics, first, last, duplicates_dropped, unparsed_dates,
    unreadable_values (cells that are not a plain number), conflicts (a `one` metric with two values on a day: the days, never a value chosen)}."""
    specs = {}
    for text in column:
        key, metric, unit, how = _spec(text)
        specs[key] = (metric, unit, how)
    pair = tuple(p.strip() for p in long.split(",")) if long else None
    if pair is not None and (len(pair) != 2 or not all(pair)):
        raise ValidationError("--long is <metric column>,<value column>", code="BAD_COLUMN")
    stats = {"unparsed_dates": 0, "unreadable_values": 0}
    seen, by_day, hashes = set(), defaultdict(list), {}
    dropped = 0
    for name in file:
        path = Path(name)
        if not path.is_file():
            raise NotFound(f"input file not found: {path.name}", code="FILE_NOT_FOUND")
        hashes[path.name] = sha256_file(path)
        for raw, day, key, value in _readings(path, date_col, date_format, specs, pair, stats):
            if (raw, key, value) in seen:  # the same reading in an earlier export (overlapping ranges)
                dropped += 1
                continue
            seen.add((raw, key, value))
            by_day[(day, key)].append(value)
    rows, conflicts = [], defaultdict(list)
    for (day, key), values in sorted(by_day.items()):
        metric, unit, how = specs[key]
        if how == "one" and len(set(values)) > 1:
            conflicts[metric].append(day)
            continue
        value = values[0] if how == "one" else PER_DAY[how](values)
        rows.append({"date": day, "metric": metric, "value": f"{value:.6g}", "unit": unit, "source": source})
    write_rows(Path(out), COLUMNS, rows)
    metrics = defaultdict(int)
    for r in rows:
        metrics[r["metric"]] += 1
    return {"out": out, "sha256": hashes, "rows": len(rows), "metrics": dict(metrics),
            "first": rows[0]["date"] if rows else None, "last": rows[-1]["date"] if rows else None,
            "duplicates_dropped": dropped, **stats, "conflicts": dict(conflicts)}


def _how(text: str) -> tuple[str, str, float | None]:
    """`<metric>=mean`, `<metric>=weekly` or `<metric>=weekly-days-at-least:<x>`."""
    metric, sep, how = text.partition("=")
    kind, _, x = how.partition(":")
    ok = sep and metric.strip() and kind in MONTH_HOW and (kind == "weekly-days-at-least") == bool(x)
    threshold = number(x) if x else None
    if not ok or (x and threshold is None):
        raise ValidationError(f"--metric {text!r}: write <metric>=mean, <metric>=weekly or "
                              "<metric>=weekly-days-at-least:<x>", code="BAD_METRIC")
    return metric.strip(), kind, threshold


def months(daily_file: str, metric: list[str], through: str, out: str, min_days: int = MONTH_MIN_DAYS,
           primary: dict[str, str] | None = None) -> dict[str, Any]:
    """Write one row per metric, source and calendar month up to `through` (YYYY-MM, the last closed month):
    `month,metric,how,source,value,unit,days`, a row per `--metric` (a metric may be asked two ways). mean: the mean of the days; weekly: the month's total / (days in the month
    / 7); weekly-days-at-least:x: the days with a value of at least x / (days in the month / 7). A month with fewer
    than `min_days` days is in `skipped`, never in the file. With `primary` (metric -> source, the instance's
    store), a metric's other sources are left out, and a metric asked with two sources and no primary is refused.
    Returns {out, rows, min_days, skipped, later (months after `through`, not written), not_primary (per metric
    the sources left out)}."""
    try:
        last = datetime.strptime(through, "%Y-%m").date()
    except ValueError:
        raise ValidationError("--through is the last closed month, YYYY-MM", code="BAD_MONTH") from None
    if min_days < 1:
        raise ValidationError("--min-days is at least 1", code="BAD_MIN_DAYS")
    wanted: dict[str, list[tuple[str, str, float | None]]] = defaultdict(list)  # one metric may be read two ways
    for text in metric:
        name, kind, x = _how(text)
        wanted[name].append((text.partition("=")[2], kind, x))
    path = Path(daily_file)
    if not path.is_file():
        raise NotFound(f"input file not found: {path.name}", code="FILE_NOT_FOUND")
    groups, units, later, sources = defaultdict(list), {}, set(), defaultdict(set)
    for row in read_rows(path):
        if row.get("metric") not in wanted or (value := number(row.get("value", ""))) is None:
            continue
        day = date.fromisoformat(row["date"])
        month = day.strftime("%Y-%m")
        if (day.year, day.month) > (last.year, last.month):
            later.add(month)
            continue
        sources[row["metric"]].add(row.get("source", ""))
        if primary is not None and primary.get(row["metric"], row.get("source")) != row.get("source"):
            continue
        groups[(row["metric"], row.get("source", ""), month)].append(value)
        units[row["metric"]] = row.get("unit", "")
    if primary is not None and (unset := {m: s for m, s in sources.items() if len(s) > 1 and m not in primary}):
        raise ValidationError("no primary source for " + ", ".join(sorted(unset)), code="PRIMARY_REQUIRED",
                              hint="plsi wearables primary --instance <instance> --metric <metric> --source <source>",
                              violations=[{"metric": m, "sources": ", ".join(sorted(s))} for m, s in sorted(unset.items())])
    rows, skipped = [], []
    for (name, src, month), values in sorted(groups.items()):
        entry = {"month": month, "metric": name, "source": src, "days": len(values)}
        if len(values) < min_days:
            skipped.append(entry)
            continue
        y, m = map(int, month.split("-"))
        weeks = calendar.monthrange(y, m)[1] / 7
        for how, kind, x in wanted[name]:
            value = fmean(values) if kind == "mean" else sum(values) / weeks if kind == "weekly" \
                else sum(v >= x for v in values) / weeks
            unit = "d/wk" if kind == "weekly-days-at-least" else units[name] + ("/wk" if kind == "weekly" else "")
            rows.append({**entry, "how": how, "value": f"{value:.6g}", "unit": unit})
    write_rows(Path(out), ("month", "metric", "how", "source", "value", "unit", "days"), rows)
    not_primary = {m: sorted(s - {primary[m]}) for m, s in sorted(sources.items()) if primary and m in primary and len(s) > 1}
    return {"out": out, "rows": len(rows), "min_days": min_days, "skipped": skipped, "later": sorted(later),
            "not_primary": not_primary}


def read_rows(path: Path) -> Iterator[dict[str, str]]:
    """The rows of a daily.csv, line by line."""
    with path.open(encoding="utf-8", newline="") as fh:
        yield from csv.DictReader(fh)
