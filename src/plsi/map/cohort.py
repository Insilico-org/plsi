"""How many people born in the same year as the user, worldwide, they have already outlived: from the UN WPP World
tables the agent downloads into `<PLSI_HOME>/data/` (skill `nostradamus/lifespan`), so it needs nothing but a birth
year. Nothing ships with PLSI: the newest revision present is read.

The birth cohort's survivors to age x are the product of 1 - q(a) over each age a below x, every q taken from the
World period life table of the calendar year the cohort was that age (years after the table's last take its last;
years before its first take its first, and `approximate` says so: those cohorts' early deaths are undercounted).
Outlived: the share of the cohort's births who died before the user's age this year, and that share of the year's
births worldwide. The World rows are kept once in `<PLSI_HOME>/data/world-cohort.json`, refreshed when the
downloads change."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

from plsi import files
from plsi.errors import ValidationError
from plsi.map.survival import WORLD_LOC, open_csv
from plsi.paths import plsi_home
from plsi.tuning import WPP_MAX_AGE

LIFE_TABLES = "WPP*_Life_Table_Complete_Medium_Both_*.csv*"  # single ages, both sexes, every location
INDICATORS = "WPP*_Demographic_Indicators_Medium.csv*"  # births per year, every location


def present(pattern: str) -> Path | None:
    """The newest download in `<PLSI_HOME>/data/` matching a WPP file pattern, or None."""
    found = sorted((plsi_home() / "data").glob(pattern))
    return found[-1] if found else None


def _world(path: Path, value: str, ages: bool) -> dict[str, float]:
    out: dict[str, float] = {}
    with open_csv(path) as handle:
        for r in csv.DictReader(handle):
            if r["LocID"] == WORLD_LOC and r[value]:
                out[f"{r['Time']}:{r['AgeGrpStart']}" if ages else r["Time"]] = float(r[value])
    return out


def _tables() -> dict[str, Any] | None:
    """{source, q {"year:age": qx}, births {year: thousands}} from the downloads, or None while one is missing."""
    lt, di = present(LIFE_TABLES), present(INDICATORS)
    if lt is None or di is None:
        return None
    source = f"{lt.name} {lt.stat().st_size}; {di.name} {di.stat().st_size}"
    kept = plsi_home() / "data" / "world-cohort.json"
    if kept.is_file() and (cached := files.load_json(kept)).get("source") == source:
        return cached
    tables = {"source": source, "q": _world(lt, "qx", True), "births": _world(di, "Births", False)}
    files.atomic_write_json(kept, tables)
    return tables


def outlived(birth_year: int, year: int) -> dict[str, Any] | None:
    """{born, outlived_pct, outlived, approximate}: of the people born worldwide in `birth_year`, the share and
    number who died before reaching the user's age in `year`. None until the WPP files are downloaded."""
    age = year - birth_year
    if not 0 < age <= WPP_MAX_AGE:
        raise ValidationError(f"born in {birth_year}: outside the World table's ages", code="BAD_BIRTH_YEAR")
    if (tables := _tables()) is None:
        return None
    q = tables["q"]
    years = sorted({int(k.split(":")[0]) for k in q})
    alive = 1.0
    for a in range(age):
        key = f"{min(max(birth_year + a, years[0]), years[-1])}:{a}"
        if key not in q:
            raise ValidationError(f"the World life table has no age {a} for {key.split(':')[0]}", code="BAD_WPP_FILE",
                                  hint="download the Life_Table_Complete file again (single ages 0-100)")
        alive *= 1 - q[key]
    births = tables["births"].get(str(birth_year))
    born = None if births is None else births * 1000
    return {"born": None if born is None else round(born), "outlived_pct": round((1 - alive) * 100, 1),
            "outlived": None if born is None else round(born * (1 - alive)), "approximate": birth_year < years[0]}
