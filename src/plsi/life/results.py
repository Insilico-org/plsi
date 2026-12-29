"""How a recorded result reads, wherever it is shown (the clinic dashboard, the weekly report, the workbook, the
Rewind): its day, its value as text, its printed range, whether it is outside that range, its group and its name."""

from __future__ import annotations

from datetime import date, datetime

from plsi.life.models import Observation
from plsi.vocab import MeasureGroup, ObservationKind, OriginKind


def day(t: datetime | date | str | None) -> str:
    if isinstance(t, datetime):
        t = t.date()
    return t.isoformat() if isinstance(t, date) else (t or "")[:10]


def value(o: Observation) -> str:
    if o.value_quantity is not None:
        return (o.value_comparator.value if o.value_comparator else "") + f"{round(o.value_quantity, 4):g}"
    if o.value_bool is not None:
        return "yes" if o.value_bool else "no"
    return o.value_text or ""


def ref_range(o: Observation) -> str:
    if o.ref_low is None and o.ref_high is None:
        return ""
    return "–".join("" if v is None else f"{v:g}" for v in (o.ref_low, o.ref_high))


def beyond(v: float, low: float | None, high: float | None) -> bool:
    """A value below `low` or above `high`; a missing limit never counts."""
    return (low is not None and v < low) or (high is not None and v > high)


def outside(o: Observation) -> bool:
    """The lab's own flag, else the report's own range; neither: never outside."""
    v = o.value_quantity
    return o.flag is not None or (v is not None and beyond(v, o.ref_low, o.ref_high))


def group(o: Observation) -> str:
    """A MeasureGroup for a measurement, else the observation's kind."""
    if o.kind != ObservationKind.MEASUREMENT:
        return o.kind.value
    if o.origin.kind in (OriginKind.DEVICE, OriginKind.EXTENSION):
        return MeasureGroup.DEVICE.value
    lab = o.specimen or o.ref_low is not None or o.ref_high is not None or o.flag or o.origin.kind == OriginKind.METHYLATION
    return (MeasureGroup.LAB if lab else MeasureGroup.BODY).value


def title(o: Observation) -> str:
    """The test's coded name, else as written on the report."""
    return (o.code.display if o.code and o.code.display else o.original_text).strip()
