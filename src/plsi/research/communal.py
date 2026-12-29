"""Idle research capacity goes to the communal projects, never to a topic nobody chose: when no project of the
user's has an active topic, the chain's runs do tasks for a communal project (today only HLT, the Human Longevity
Therapeutics encyclopedia) inside the research share, metered like any run: one task a run, at most HLT_IDLE_TASKS
a day. PLSI hands each task to its bots (`orchestrator/hlt`, Idle research) with no card and ends the run with how
many it handed over; after every HLT_IDLE_TASKS of them the user gets one summary and the "Another HLT drug?" card."""

from __future__ import annotations

from typing import Any

from plsi import team
from plsi.research import ledger, runs, store
from plsi.research.tuning import HLT_IDLE_TASKS
from plsi.vocab.research import CommunalProject, KickSource, RunEvent

END_WITH = ("plsi research run --end --run {run} --usage <percent of this week's limit used, read now> "
            "--contributed <tasks handed over: 0 when none was waiting>")


def start(rid: str, source: KickSource, usage: float) -> dict[str, Any]:
    """Log the start of a communal run and say what it does."""
    runs.log(RunEvent.START, rid, source, communal=str(CommunalProject.HLT), usage=usage, day=store.today())
    return {"run": rid, "source": str(source), "communal": str(CommunalProject.HLT),
            "why": "no research project has an active topic, so today's research share goes to HLT",
            "then": "orchestrator/hlt Idle research: one HLT task with no card, then " + END_WITH.format(run=rid)}


def settle(rise: float | None, contributed: int, day: str) -> dict[str, Any]:
    """A communal run's charge: the meter's rise, and its tasks counted as moves so two empty runs end the day as
    a project's do. It has no topics, findings or questions, so it carries none."""
    return {"day": day, "rise": rise, "moves": contributed, "meter_fell": rise is None}


def _handed_over(lines: list[dict[str, Any]], day: str | None = None) -> int:
    """Tasks the communal runs handed over: on `day`, or ever."""
    return sum(int(line.get("moves") or 0) for line in lines
               if line.get("event") == RunEvent.END and line.get("communal") and (day is None or line.get("day") == day))


def batch(lines: list[dict[str, Any]], contributed: int) -> dict[str, Any]:
    """After a communal run ended: the tasks handed over today, and `summary_due` when this run's tasks completed a
    batch of HLT_IDLE_TASKS since the user last heard of them."""
    total = _handed_over(lines)
    return {"today": _handed_over(lines, store.today()), "of": HLT_IDLE_TASKS,
            "summary_due": total // HLT_IDLE_TASKS > (total - contributed) // HLT_IDLE_TASKS}


def available(lines: list[dict[str, Any]]) -> bool:
    """Whether a communal run may start: research is on, the user has not stopped HLT (`team.hlt_off`) and today's
    runs handed over fewer than HLT_IDLE_TASKS tasks."""
    return not ledger.is_off() and not team.hlt_off() and _handed_over(lines, store.today()) < HLT_IDLE_TASKS
