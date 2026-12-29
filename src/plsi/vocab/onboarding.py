"""The onboarding vocabulary: the setup feedback stages and marks, their severity, and the interview topics."""

from __future__ import annotations

from enum import StrEnum

__all__ = ["FeedbackStage", "FeedbackMark", "FeedbackSeverity", "InterviewTopic", "UpdateStep"]


class FeedbackStage(StrEnum):
    """Setup stages of plsi.md, then use."""

    INSTALL = "install"
    TEAM = "team"
    CHOICES = "choices"
    INTERVIEW = "interview"
    SPECIALISTS = "specialists"
    CONNECTORS = "connectors"
    INSTANCE = "instance"
    ROUTINES = "routines"
    MOTHERSHIP = "mothership"
    WELCOME = "welcome"
    RECORDS = "records"
    PLANS = "plans"
    RESEARCH = "research"
    OTHER = "other"


class FeedbackMark(StrEnum):
    """A `feedback mark` that is not a stage."""

    DONE = "done"  # ends the last setup stage


class FeedbackSeverity(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class InterviewTopic(StrEnum):
    """The onboarding interview's topics in the order asked (`orchestrator/talk`; `plsi interview save`)."""

    PURPOSE = "purpose"
    ABOUT = "about"  # birth year, sex, country, ethnicity
    HEALTH = "health"
    MEDICATIONS = "medications"
    LIFESTYLE = "lifestyle"
    GOALS = "goals"
    SPECIALISTS = "specialists"
    EXTRAS = "extras"


class UpdateStep(StrEnum):
    """What `plsi update finish` still needs before it records the installed version."""

    CREATE_ROUTINE = "create_routine"  # missing or paused: create it, or resume it
    DELETE_ROUTINE = "delete_routine"  # a PLSI routine no longer in the routine table
    JOIN_HLT = "join_hlt"  # research is on and idle research is not attached to HLT
    WEEKLY_REPORT = "weekly_report"  # own health on and no weekly report written in the last week
