"""PLSI's routines: which hub owns each, where its text is, and the release that last changed that text.
`plsi routines check` compares them with the routines a hub has, for the update check: routines not in this
table, routines another hub owns, routines whose text changed since the version the install had, and the routines
this team must have that the hub lacks."""

from __future__ import annotations

import json
from typing import Any, NamedTuple

from plsi import purpose, team
from plsi.errors import ValidationError
from plsi.release import version_tuple
from plsi.research import meter
from plsi.vocab import BotRole, Purpose

PREFIX = "PLSI "
PRIMARY = "primary"  # the hub that ran plsi.md


class Routine(NamedTuple):
    owner: str  # a hub's role, or PRIMARY; a hub not on the team hands its routines to the primary hub
    text: str  # where the routine's text is written
    changed: str | None = None  # the release that last changed the text; a routine saved before it is saved again


ROUTINES: dict[str, Routine] = {
    "PLSI weekly report": Routine(BotRole.ORCHESTRATOR, "plsi.md step 10", "0.8.1"),
    "PLSI talk": Routine(BotRole.ORCHESTRATOR, "orchestrator/talk step 4"),
    "PLSI longevity digest": Routine(BotRole.ORCHESTRATOR, "plsi.md step 11"),
    "PLSI Mothership": Routine(BotRole.ORCHESTRATOR, "plsi.md step 12"),
    "PLSI workout": Routine(BotRole.ORCHESTRATOR, "plsi.md step 15"),
    "PLSI research run": Routine(BotRole.LAB, "lab/daily step 1", "0.6.0"),
    "PLSI research watchdog": Routine(BotRole.LAB, "lab/daily step 1", "0.7.0"),
    "PLSI patient mail": Routine(BotRole.CLINIC, "clinic/panel"),
    "PLSI panel overview": Routine(BotRole.CLINIC, "clinic/panel"),
    "PLSI clinic sync": Routine(BotRole.CLINIC, "clinic/panel"),
    "PLSI update check": Routine(PRIMARY, "plsi.md step 10"),
    "PLSI feedback": Routine(PRIMARY, "plsi.md step 14"),
    "PLSI Mothership replies": Routine(PRIMARY, "lab/research"),
    "PLSI HLT": Routine(PRIMARY, "orchestrator/hlt"),
}


def _owner(routine: Routine, hubs: set[str], primary: str | None) -> str | None:
    return routine.owner if routine.owner in hubs else primary


def spec() -> dict[str, Any]:
    """`plsi routines spec`: every PLSI routine with the hub that owns it on this team."""
    shown = team.show()
    hubs, primary = {h["role"] for h in shown["hubs"]}, shown["team"].get("primary")
    return {"routines": [{"name": n, "owner": _owner(r, hubs, primary), "text": r.text, "changed": r.changed}
                         for n, r in ROUTINES.items()]}


def required() -> set[str]:
    """The routines code knows this team must have; the rest follow choices the hubs remember."""
    found, need = purpose.purposes(), {"PLSI update check", "PLSI longevity digest"}
    if Purpose.HEALTH in found:
        need.add("PLSI weekly report")
    if not meter.is_off():
        need |= {"PLSI research run", "PLSI research watchdog"}
    if Purpose.PATIENTS in found:
        need |= {"PLSI patient mail", "PLSI panel overview"}
    return need


def check(hub: str, have: str, since: str) -> dict[str, Any]:
    """`plsi routines check --hub H --have '["PLSI ...", ...]' --since A.B.C`: of the recurring routines this hub
    has (one-time routines are never listed), those to delete (not in PLSI's routine table), to hand over (another
    hub owns them) and to save again (their text changed after `since`)."""
    try:
        names = json.loads(have)
    except ValueError:
        raise ValidationError("--have is a JSON list of routine names", code="BAD_JSON") from None
    if not isinstance(names, list) or not all(isinstance(n, str) for n in names):
        raise ValidationError("--have is a JSON list of routine names", code="BAD_JSON")
    owners = {r["name"]: r["owner"] for r in spec()["routines"]}
    ours = [n for n in names if n.startswith(PREFIX)]
    return {"delete": [n for n in ours if n not in ROUTINES],
            "hand_over": [{"name": n, "to": owners[n]} for n in ours if n in ROUTINES and owners[n] not in (hub, None)],
            "save_again": [{"name": n, "text": ROUTINES[n].text} for n in ours if n in ROUTINES and ROUTINES[n].changed
                           and version_tuple(ROUTINES[n].changed) > version_tuple(since)],
            "missing": [{"name": n, "text": ROUTINES[n].text} for n in sorted(required())
                        if owners[n] == hub and n not in ours]}
