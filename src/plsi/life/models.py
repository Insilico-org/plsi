"""Life models: observations and the deidentified subject."""

from __future__ import annotations

import calendar
import re
from datetime import date, timedelta
from typing import Annotated, Any, Literal

from pydantic import Field, model_validator

from plsi.events import register_payload
from plsi.life.deid import AGE_GROUP_90, PROFILE
from plsi.life.units import DOSE_UNITS
from plsi.models import Code, EventId, Model, Sha256Hex, UtcTime
from plsi.vocab import (ClinicalStatus, Comparator, DatePrecision, Ethnicity, EventType, LabFlag, ObservationKind, OriginKind,
                        Relation, Sex, TimeBasis, Weekday)

DOCUMENT_RE = r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$"
ORIGINAL_TEXT_MAX = 200
Reason = Annotated[str, Field(min_length=1, max_length=500)]
_DAY_RE, _MONTH_RE = re.compile(r"\d{4}-\d{2}-\d{2}"), re.compile(r"\d{4}-\d{2}")


class Origin(Model):
    """Provenance of an observation. Never a path or filename (deid profile plsi-limited-v1)."""

    kind: OriginKind
    file_sha256: Sha256Hex | None = None
    page: int | None = Field(default=None, ge=1)
    record_id: str | None = Field(default=None, max_length=128)
    document: Annotated[str, Field(pattern=DOCUMENT_RE)] | None = None  # one source document across its versions (plsi revise), e.g. its Drive file id


class Schedule(Model):
    """When a medication or supplement is taken, kept on this computer like `dose`: the weekdays (none: every day)
    and the local times of day, HH:MM (none: once on each of those days)."""

    weekdays: list[Weekday] = Field(default_factory=list, max_length=7)
    times: list[Annotated[str, Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")]] = Field(default_factory=list, max_length=24)

    def planned(self, start: date, end: date) -> int:
        """Doses planned from `start` to `end`, both days included."""
        days = list(Weekday)
        taken = sum(1 for n in range((end - start).days + 1)
                    if not self.weekdays or days[(start + timedelta(days=n)).weekday()] in self.weekdays)
        return taken * max(len(self.times), 1)


class ObservationInput(Model):
    kind: ObservationKind
    code: Code | None = None
    original_text: str = Field(min_length=1, max_length=ORIGINAL_TEXT_MAX)
    value_quantity: float | None = None
    value_text: str | None = None
    value_bool: bool | None = None
    value_comparator: Comparator | None = None
    unit: str | None = Field(default=None, max_length=64)
    # the unit exactly as printed, when `unit` is the reading chosen for a misprint or OCR slip (`plsi calc place`)
    unit_printed: str | None = Field(default=None, max_length=64)
    effective_at: UtcTime
    effective_basis: TimeBasis = TimeBasis.DOCUMENT
    effective_precision: DatePrecision | None = None  # set from a bare date (day) or YYYY-MM (month); None: a time
    effective_end: UtcTime | None = None
    specimen: str | None = Field(default=None, max_length=64)
    clinical_status: ClinicalStatus | None = None
    dose: str | None = Field(default=None, max_length=200)  # as written; never leaves
    dose_quantity: float | None = Field(default=None, gt=0)  # structured dose, with dose_unit (UCUM); may be shared
    dose_unit: str | None = Field(default=None, min_length=1, max_length=64,
                                  description="UCUM; may be shared only as one of: " + ", ".join(sorted(DOSE_UNITS)))
    schedule: Schedule | None = None  # weekdays and times of day; never leaves
    fasting: bool | None = None
    ref_low: float | None = None  # the reference range printed on this report, in `unit`; never leaves
    ref_high: float | None = None
    flag: LabFlag | None = None  # the lab's own mark on this result; never leaves
    repeat: bool = False
    origin: Origin

    @model_validator(mode="before")
    @classmethod
    def _precision(cls, data: Any) -> Any:
        """A bare date is that day, a "YYYY-MM" its month's first day; either sets `effective_precision`. An
        `effective_end` written "YYYY-MM" is its month's last day."""
        end = data.get("effective_end") if isinstance(data, dict) else None
        if isinstance(end, str) and _MONTH_RE.fullmatch(end := end.strip()):
            year, month = int(end[:4]), int(end[5:])
            data = {**data, "effective_end": f"{end}-{calendar.monthrange(year, month)[1]:02d}"}
        at = data.get("effective_at") if isinstance(data, dict) else None
        if not isinstance(at, str) or "effective_precision" in data:
            return data
        if _MONTH_RE.fullmatch(at := at.strip()):
            return {**data, "effective_at": f"{at}-01", "effective_precision": DatePrecision.MONTH.value}
        return {**data, "effective_precision": DatePrecision.DAY.value} if _DAY_RE.fullmatch(at) else data

    @model_validator(mode="after")
    def _structure(self) -> ObservationInput:
        values = [self.value_quantity, self.value_text, self.value_bool]
        if sum(v is not None for v in values) != 1:
            raise ValueError("exactly one of value_quantity, value_text, value_bool is required "
                             "(a yes/no item takes value_bool: true or false)")
        if self.value_comparator is not None and self.value_quantity is None:
            raise ValueError("value_comparator requires value_quantity")
        if (self.dose_quantity is None) != (self.dose_unit is None):
            raise ValueError("dose_quantity and dose_unit go together")
        if self.ref_low is not None and self.ref_high is not None and self.ref_low > self.ref_high:
            raise ValueError("ref_low is above ref_high")
        if self.effective_end is not None and self.effective_end < self.effective_at:
            raise ValueError("effective_end is before effective_at")
        return self


def item_key(obs: ObservationInput) -> tuple[str, str]:
    """One item across its observations: (code system, code), else ("text", the label in lower case)."""
    return (obs.code.system.value, obs.code.code) if obs.code else ("text", obs.original_text.lower())


def precision(obs: ObservationInput) -> DatePrecision | None:
    """The date precision of an observation; one stored without the field is a day when it is at 12:00 UTC exactly,
    the time a bare date is stored at (plsi.clock.parse_time)."""
    if obs.effective_precision is not None:
        return obs.effective_precision
    t = obs.effective_at
    return DatePrecision.DAY if (t.hour, t.minute, t.second, t.microsecond) == (12, 0, 0, 0) else None


class Observation(ObservationInput):
    """Stored observation: `unit` is UCUM-syntax-normalized, `unit_original` as reported. Values never converted."""

    unit_original: str | None = None


class RetractionInput(Model):
    reason: Reason


class Retraction(Model):
    target_event_id: EventId
    reason: Reason
    replacement_event_id: EventId | None = None


class Subject(Model):
    subject_id: Annotated[str, Field(pattern=r"^s_[0-9a-f]{12}$")]
    birth_year: int | None = Field(default=None, ge=1900, le=2100)
    age_group: Literal[AGE_GROUP_90] | None = None
    sex: Sex = Sex.UNKNOWN
    relation: Relation | None = None  # to the user; None when not given
    country: Annotated[str, Field(pattern=r"^[A-Z]{3}$")] | None = None  # ISO 3166 alpha-3 of residence: life tables, base rates
    ethnicity: Ethnicity | None = None
    deid_profile: Literal[PROFILE] = PROFILE
    created_at: UtcTime

    @model_validator(mode="after")
    def _age(self) -> Subject:
        if self.age_group and self.birth_year is not None:
            raise ValueError("age_group 90+ requires birth_year null")
        return self


register_payload(EventType.OBSERVATION, Observation)
register_payload(EventType.RETRACTION, Retraction)
