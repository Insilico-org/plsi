"""The reconcile step of `plsi ingest`: conflicts between new observations and the recorded ones (or earlier rows of
the same input), and the status clashes the projection and the Mothership package both read. Reads only."""

from __future__ import annotations

from typing import Any

from plsi.errors import ValidationError
from plsi.events import Event
from plsi.life.loinc import shipped_coordinates
from plsi.life.models import Observation, item_key, precision
from plsi.tuning import STATED_WINDOW
from plsi.vocab import (
    ClinicalStatus,
    ConflictKind,
    DatePrecision,
    ObservationKind,
    OriginKind,
    TimeBasis,
)

# A wearable or imported metric holds one mean per closed calendar month: the coordinates of MONTHLY_MAP whose label
# says MONTHLY_LABEL.
MONTHLY_MAP = "sleep_activity"
MONTHLY_LABEL = "calendar-month mean"
MONTHLY_ORIGINS = (OriginKind.DEVICE, OriginKind.CSV, OriginKind.EXTENSION)  # the wearable import paths
_SPAN = {None: 0, DatePrecision.DAY: 1, DatePrecision.MONTH: 2}
_FORM = {DatePrecision.DAY: "%Y-%m-%d", DatePrecision.MONTH: "%Y-%m"}
_KNOWN = (ClinicalStatus.ACTIVE, ClinicalStatus.STOPPED, ClinicalStatus.RESOLVED)


def _monthly_codes() -> dict[tuple[str, str], str]:
    """(system, code) -> coordinate id of every code a calendar-month-mean coordinate accepts (not vo2_max)."""
    out = {(str(k["system"]), str(k["code"])): c["id"] for c in shipped_coordinates(MONTHLY_MAP)
           if MONTHLY_LABEL in c.get("label", "") for k in (c.get("accepts") or {}).get("codes") or []}
    if not out:  # the check keys on the label text: a relabelled map must not switch it off silently
        raise ValidationError(f"{MONTHLY_MAP}.yaml has no {MONTHLY_LABEL!r} coordinate", code="MAP_INVALID")
    return out


def _month(obs: Observation, codes: dict[tuple[str, str], str]) -> tuple[str, str] | None:
    """(coordinate id, YYYY-MM) of a device or CSV-imported monthly mean, else None."""
    if obs.code is None or obs.origin.kind not in MONTHLY_ORIGINS:
        return None
    coordinate = codes.get((obs.code.system.value, obs.code.code))
    return (coordinate, obs.effective_at.strftime("%Y-%m")) if coordinate else None


def _same_time(a: Observation, b: Observation) -> bool:
    """One moment, or the coarser date of the two (a day, a month) holds the other's time."""
    if a.effective_at == b.effective_at:
        return True
    pa, pb = precision(a), precision(b)
    if _SPAN[pa] == _SPAN[pb]:
        return False
    form = _FORM[pa if _SPAN[pa] > _SPAN[pb] else pb]  # type: ignore[index]
    return a.effective_at.strftime(form) == b.effective_at.strftime(form)


def _value(o: Observation) -> tuple[Any, ...]:
    return o.value_quantity, o.unit, o.value_comparator, o.value_text, o.value_bool


def clash(old: Observation, new: Observation) -> ConflictKind | None:
    """Why `new` conflicts with `old`, an observation of the same kind and item recorded or listed before it:
    another known clinical status at the same time; a stated or assumed value the document now gives (within
    STATED_WINDOW); the same result dated once by its day or month and once by its time. A new row marked `repeat`
    is a second reading, never a stated or same-draw conflict."""
    if old.clinical_status in _KNOWN and new.clinical_status in _KNOWN and old.clinical_status != new.clinical_status \
            and _same_time(old, new):
        return ConflictKind.STATUS
    if new.kind != ObservationKind.MEASUREMENT or new.repeat:
        return None
    if old.effective_basis != TimeBasis.DOCUMENT and new.effective_basis == TimeBasis.DOCUMENT \
            and abs(new.effective_at - old.effective_at) <= STATED_WINDOW:
        return ConflictKind.STATED
    if _value(old) == _value(new) and old.effective_at != new.effective_at and _same_time(old, new):
        return ConflictKind.SAME_DRAW
    return None


def conflicts(recorded: list[Event], fresh: list[Observation]) -> list[dict[str, Any]]:
    """[{row, with, kind, coordinate?, month?}]: each new row (its position in `fresh`) against the active recorded
    observations (`with` an event id) and the rows before it (`with` that row's position); every conflict is listed."""
    codes = _monthly_codes()
    months: dict[tuple[str, str], str | int] = {}
    items: dict[tuple[str, tuple[str, str]], list[tuple[str | int, Observation]]] = {}
    for e in recorded:
        if (k := _month(e.payload, codes)) is not None:
            months.setdefault(k, e.id)
        items.setdefault((e.payload.kind.value, item_key(e.payload)), []).append((e.id, e.payload))
    out: list[dict[str, Any]] = []
    for n, obs in enumerate(fresh):
        if (k := _month(obs, codes)) is not None:
            if k in months:
                out.append({"row": n, "with": months[k], "kind": ConflictKind.MONTH.value, "coordinate": k[0], "month": k[1]})
            else:
                months[k] = n
        same = items.setdefault((obs.kind.value, item_key(obs)), [])
        out += [{"row": n, "with": ref, "kind": why.value} for ref, old in same if (why := clash(old, obs))]
        same.append((n, obs))
    return out


def status_clashes(events: list[Event]) -> set[str]:
    """Ids of the active observations whose item has another known clinical status at the same time: neither is
    taken as the item's status until one is retracted."""
    items: dict[tuple[str, tuple[str, str]], list[Event]] = {}
    for e in events:
        if e.payload.clinical_status in _KNOWN:
            items.setdefault((e.payload.kind.value, item_key(e.payload)), []).append(e)
    out: set[str] = set()
    for group in items.values():
        for n, a in enumerate(group):
            out |= {x.id for b in group[n + 1:] if clash(a.payload, b.payload) == ConflictKind.STATUS for x in (a, b)}
    return out
