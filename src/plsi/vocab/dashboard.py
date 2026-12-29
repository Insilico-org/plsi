"""The dashboard vocabulary: export and report formats, live pages, and the blocks, icons, levels and groups a
dashboard draws with."""

from __future__ import annotations

from enum import StrEnum

__all__ = ["AlertLevel", "BlockIcon", "BlockType", "ExportFormat", "LifespanSince", "LivePage", "MarkerOutlook", "MeasureGroup", "ReportFormat", "WeeklyTrend"]


class ExportFormat(StrEnum):
    JSON = "json"
    CSV = "csv"


class ReportFormat(StrEnum):
    HTML = "html"
    PDF = "pdf"


class LivePage(StrEnum):
    """A page a command rewrites in place after it changes what the page shows (`Cmd.refresh`)."""

    CLINIC = "clinic"  # the physician's clinic dashboard
    JOURNAL = "journal"  # the lab journal


class BlockType(StrEnum):
    MARKDOWN = "markdown"
    KV = "kv"
    TABLE = "table"
    TIMESERIES = "timeseries"
    LIST = "list"
    TIMELINE = "timeline"
    PARTS = "parts"  # one whole split into at most 6 parts
    METER = "meter"  # one share against its total
    SCALE = "scale"  # marks on one number line, e.g. ages
    BARS = "bars"  # signed amounts around zero


class BlockIcon(StrEnum):
    """The line icon beside a dashboard section's title."""

    PATIENT = "patient"
    PANEL = "panel"
    VISITS = "visits"
    LAB = "lab"
    VITALS = "vitals"
    DEVICE = "device"
    MEDICINE = "medicine"
    CONDITION = "condition"
    DIET = "diet"
    PLAN = "plan"
    FOLLOW_UP = "follow_up"
    FILE = "file"
    TREND = "trend"
    ALERT = "alert"
    NOTE = "note"
    AGE = "age"


class AlertLevel(StrEnum):
    """How a dashboard marks a timeline event, a table cell or a part; neutral is a part with no status."""

    INFO = "info"
    WATCH = "watch"
    HIGH = "high"
    NEUTRAL = "neutral"


class MeasureGroup(StrEnum):
    """Where the clinic dashboard shows a measurement."""

    LAB = "lab"  # carries a specimen, a report range, a lab flag, or came from a methylation array
    DEVICE = "device"  # a wearable or importer extension
    BODY = "body"  # everything else: weight, blood pressure and other vitals


class WeeklyTrend(StrEnum):
    """A measure's week against its usual weeks (plsi.reports.weekly)."""

    STEADY = "steady"
    HIGHER = "higher"  # at least WEEKLY_SHIFT_SD above the usual week
    LOWER = "lower"
    BROKE_HIGH = "broke_high"  # at least WEEKLY_BREAK_SD above, with WEEKLY_BREAK_MIN_DAYS days and WEEKLY_MIN_CHANGE_PCT: a broken trend
    BROKE_LOW = "broke_low"
    TOO_NEW = "too_new"  # fewer than WEEKLY_MIN_WEEKS earlier weeks


class LifespanSince(StrEnum):
    """What the newest month's expected total lifespan is compared with (plsi.reports.lifespan)."""

    LAST_YEAR = "same_month_last_year"
    FIRST = "first_month"  # no month a year earlier: the first month judged


class MarkerOutlook(StrEnum):
    """Where a lab result is expected to stand, from Nostradamus's projection against its printed range (plsi.reports.markers)."""

    OUT_NOW = "out_now"  # expected outside its range today
    OUT_WITHIN_YEAR = "out_within_year"  # inside today, expected outside within a year
    MAY_LEAVE = "may_leave"  # expected inside, but the range of the projection crosses a limit
    IN_RANGE = "in_range"
