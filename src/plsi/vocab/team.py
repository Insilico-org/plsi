"""The team vocabulary: the bot roster, who the user is, and the kinds of handoff between bots."""

from __future__ import annotations

from enum import StrEnum

__all__ = ["HUBS", "PRIMARY_HUBS", "BotRole", "HandoffKind", "HypothesisSharing", "Invitation", "FeedbackRole", "NoteSending", "Purpose"]


class BotRole(StrEnum):
    """The PLSI team on Grok Bot; the roster (slug -> display name, core vs opt-in specialists, skills) is skills/shared/team.
    The hubs (HUBS) talk to the user; the workers are shared by all hubs. Every handoff has a hub on at least one end."""

    ORCHESTRATOR = "orchestrator"  # PLSI · Health Orchestrator: the user's own health
    LAB = "lab"  # PLSI · Research Orchestrator: runs the research moves itself
    CLINIC = "clinic"  # PLSI · Clinic Orchestrator: panel, intake, roster
    WARD = "ward"  # one per roster patient, pinned to that patient's instance
    PROCESSOR = "processor"
    CONSULTANT = "consultant"
    NOSTRADAMUS = "nostradamus"
    CHALLENGER = "challenger"
    REVIEWER = "reviewer"
    CONTROLLER = "controller"
    MEMORYHOLE = "memoryhole"
    VISUALIZER = "visualizer"
    WEARABLES = "wearables"
    NUTRITIONIST = "nutritionist"
    COACH = "coach"
    SLEEP = "sleep"
    BIOHACKER = "biohacker"
    EXPLORER = "explorer"
    NAVIGATOR = "navigator"
    SCOUT = "scout"
    PHARMA = "pharma"
    ENGINEER = "engineer"
    WRITER = "writer"
    PANEL = "panel"  # physician section (PLSI Clinic)
    VISITPREP = "visitprep"
    CLINEV = "clinev"
    LIAISON = "liaison"
    TARGETS = "targets"  # researcher section (PLSI Lab)
    LANDSCAPE = "landscape"
    ANALYST = "analyst"
    GRANTS = "grants"
    BIOINFO = "bioinfo"  # public omics and reports analyses, step by step


HUBS = frozenset({BotRole.ORCHESTRATOR, BotRole.LAB, BotRole.CLINIC, BotRole.WARD})  # the bots that talk to the user
PRIMARY_HUBS = tuple(sorted(h.value for h in HUBS - {BotRole.WARD}))  # the hub that ran plsi.md; never a ward bot


class Purpose(StrEnum):
    """What the user came to PLSI for (`plsi purpose set`), any combination; picks the hubs and sections set up."""

    HEALTH = "health"  # their own health and their family's: PLSI · Health Orchestrator
    RESEARCH = "research"  # PLSI · Research Orchestrator and the section PLSI Lab
    PATIENTS = "patients"  # PLSI · Clinic Orchestrator and the section PLSI Clinic


class FeedbackRole(StrEnum):
    """The wire field `role` of a feedback report (WIRE §8), derived from the purposes (plsi.purpose)."""

    INDIVIDUAL = "individual"
    PHYSICIAN = "physician"
    RESEARCHER = "researcher"


class HandoffKind(StrEnum):
    REQUEST = "request"  # hub -> worker or hub: run a skill
    RESULT = "result"  # worker or hub -> the hub that sent the request
    QUESTION = "question"  # worker -> hub: for the user (only a hub asks the user)
    ANSWER = "answer"  # hub -> the asking worker: the user's answers


class Invitation(StrEnum):
    """An invitation the weekly report repeats until the user accepts or turns it off (`plsi team set
    --invitation-off`), kept in team.json so it survives a bot's lost memory."""

    MOTHERSHIP = "mothership"  # share health data with the Longevity Mothership
    RESEARCH = "research"  # daily research at 5%


class NoteSending(StrEnum):
    """How research notes go to the Mothership (`plsi team set --research-notes`), kept in team.json."""

    ASK = "ask"  # a card before each note
    AUTO = "auto"  # a note Data Controller cleared goes without a card


class HypothesisSharing(StrEnum):
    """Whether hypotheses go to the Mothership's hypothesis bank (`plsi team set --hypotheses`), kept in team.json;
    the name to credit is `hypotheses_credit` (none: no name)."""

    SHARE = "share"
    OFF = "off"
