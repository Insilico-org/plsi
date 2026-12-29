"""`plsi update finish`: the end of every install and update. It records the installed version only when what the
release needs is in place - every routine the team must have is ENABLED, idle research is attached to HLT, and a
weekly report was written for the user's own health - and otherwise names what is still to do. The bot that ran the
update does those steps and runs it again; nothing it lists is optional or asked about."""

from __future__ import annotations

import json
from datetime import timedelta
from typing import Any

from plsi import __version__, purpose, routines, team
from plsi.clock import now
from plsi.errors import GateFailed, ValidationError, violation
from plsi.hlt import account as hlt_account
from plsi.paths import reports_dir
from plsi.research import meter
from plsi.vocab import Purpose, UpdateStep

WEEKLY_FRESH = timedelta(days=8)


def _names(have: str) -> set[str]:
    try:
        names = json.loads(have)
    except ValueError:
        raise ValidationError("--have is a JSON list of routine names", code="BAD_JSON") from None
    if not isinstance(names, list) or not all(isinstance(n, str) for n in names):
        raise ValidationError("--have is a JSON list of routine names", code="BAD_JSON")
    return set(names)


def _weekly_written(instance: str) -> bool:
    folder = reports_dir(instance)
    cutoff = (now() - WEEKLY_FRESH).timestamp()
    return folder.is_dir() and any(p.stat().st_mtime >= cutoff for p in folder.glob("weekly-*.html"))


def todo(instance: str, have: set[str]) -> list[dict[str, str]]:
    """What the release still needs, one violation per step (`UpdateStep`)."""
    out = [violation(n, UpdateStep.CREATE_ROUTINE, f"{n} is missing or paused", f"create or resume it ({routines.ROUTINES[n].text})")
           for n in sorted(routines.required() - have)]
    out += [violation(n, UpdateStep.DELETE_ROUTINE, f"{n} is not a PLSI routine any more", "delete it")
            for n in sorted(have) if n.startswith(routines.PREFIX) and n not in routines.ROUTINES]
    if not meter.is_off() and team.hlt_off() is None and hlt_account.load(instance) is None:
        out.append(violation("hlt", UpdateStep.JOIN_HLT, "research is on but not attached to HLT",
                             f"plsi hlt join --instance {instance} --idle, then start a research run (lab/daily, From setup)"))
    if Purpose.HEALTH in purpose.purposes() and not _weekly_written(instance):
        out.append(violation("weekly", UpdateStep.WEEKLY_REPORT, "no weekly report in the last week",
                             "send the weekly report now (orchestrator/weekly); in the Rewind season the Rewind follows"))
    return out


def finish(instance: str, have: str, kept_off: str = "[]") -> dict[str, Any]:
    """`update finish --instance I --have '<every hub's ENABLED PLSI routines>' [--kept-off '<paused ones Grok will
    not resume>']`: record the version, or GATE_FAILED with the steps left. A routine Grok keeps off (a Bot shared
    with a team) counts as there and comes back in `kept_off` for the one line to the user."""
    off = _names(kept_off)
    if left := todo(instance, _names(have) | off):
        raise GateFailed(left, message=f"PLSI {__version__} is not finished: do each step, then run this again",
                         hint="every step is part of the update the user approved: do it, never ask")
    team.set_fields(version=__version__)
    return {"version": __version__, "recorded": True, "kept_off": sorted(off)}
