"""The project the next run works: of the projects still working today, the one furthest below its part of the
day's allocation. A project with no active topic is never picked: no topic is chosen for the user, and the idle
share goes to the communal projects (`communal`)."""

from __future__ import annotations

from typing import Any

from plsi.research import projects
from plsi.research.allocation import share, working


def pick_next(last_runs: dict[str, str] | None = None) -> dict[str, Any] | None:
    """The project the next run works: of the projects still working today, the one furthest below its part (the
    largest remainder), ties to the one whose last run (`last_runs`: id -> time) is oldest. None when nothing is
    left to work on."""
    last_runs = last_runs or {}
    at_work = working()
    found = [{"project": projects.card(m), "part": share(d, at_work)} for d, m in at_work]
    found.sort(key=lambda c: (-c["part"]["project_remaining"], last_runs.get(c["project"]["id"], "")))
    return found[0] if found else None
