"""The team every hub shares, kept in <PLSI_HOME>/team.json (`plsi team`): the bots set up (role, display name, the hub
that set it up, a ward bot's pinned instance), the primary hub, own health on or off, the Terms accepted, the PLSI
version installed, the user's answer on the section PLSI Sessions (ready or skipped), the weekly invitations turned
off and when the user stopped HLT. Hubs read it instead of
remembering, so the team list is the same in every hub."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from plsi import files, paths
from plsi.clock import now
from plsi.errors import NotFound, ValidationError
from plsi.vocab import HUBS, BotRole, HypothesisSharing, Invitation, NoteSending

EMPTY: dict[str, Any] = {"bots": [], "primary": None, "own_health": None, "terms_accepted": None, "version": None,
                         "sessions_section": None}


def team_path() -> Path:
    return paths.plsi_home() / "team.json"


def _read() -> dict[str, Any]:
    path = team_path()
    return {**EMPTY, **files.load_json(path)} if path.is_file() else dict(EMPTY)


@contextmanager
def _editing() -> Iterator[dict[str, Any]]:
    """Read, let the caller change, write back atomically; locked, since every hub writes the same file."""
    home = paths.plsi_home()
    home.mkdir(parents=True, exist_ok=True)
    with files.lock(home):
        team = _read()
        yield team
        team["updated_at"] = now().isoformat()
        files.atomic_write_json(team_path(), team)


def show() -> dict[str, Any]:
    """`team show`: the stored team; `stored` false (and everything empty) before the primary hub wrote it."""
    team = _read()
    hubs = [b for b in team["bots"] if b["role"] in HUBS]
    return {"team": team, "hubs": hubs, "stored": team_path().is_file()}


def set_fields(primary: str | None = None, own_health: str | None = None, terms: str | None = None,
               version: str | None = None, sessions_section: str | None = None,
               contact: str | None = None, invitation_off: str | None = None,
               invitation_on: str | None = None, research_notes: str | None = None,
               hypotheses: str | None = None, hypotheses_credit: str | None = None) -> dict[str, Any]:
    """`team set`: change the shared settings given; the rest stay. `contact` is the user's single point of contact
    (a Chief of Staff bot outside PLSI, by its name), or "none" once the user declined routing through one.
    `invitation_off` / `invitation_on`: a weekly invitation the user said to stop asking (or asked for again), kept
    in `invitations_off`. `research_notes` (ask|auto), `hypotheses` (share|off) and `hypotheses_credit` (a name, or
    "none") are the user's sharing choices for research, kept here so they survive a bot's lost memory."""
    given = {"primary": None if primary is None else BotRole(primary).value,
             "own_health": None if own_health is None else own_health == "on",
             "terms_accepted": terms, "version": version, "sessions_section": sessions_section,
             "contact": None if contact is None else contact.strip() or None,
             "research_notes": None if research_notes is None else NoteSending(research_notes).value,
             "hypotheses": None if hypotheses is None else HypothesisSharing(hypotheses).value}
    if all(v is None for v in given.values()) and invitation_off is None and invitation_on is None \
            and hypotheses_credit is None:
        raise ValidationError("nothing to set", hint="plsi team set --primary|--own-health|--terms|--version|"
                                                     "--sessions-section|--contact|--invitation-off|--invitation-on|"
                                                     "--research-notes|--hypotheses|--hypotheses-credit")
    with _editing() as team:
        team.update({k: v for k, v in given.items() if v is not None})
        if hypotheses_credit is not None:
            team["hypotheses_credit"] = None if hypotheses_credit.strip().lower() in ("", "none") else hypotheses_credit.strip()
        off = set(team.get("invitations_off") or []) | ({Invitation(invitation_off).value} if invitation_off else set())
        team["invitations_off"] = sorted(off - ({Invitation(invitation_on).value} if invitation_on else set()))
    return show()


def hlt_off() -> str | None:
    """When the user stopped HLT (`plsi hlt leave`), or None: idle research never joins or works for HLT again until
    the user joins on their own ask. Kept here, not with the account, so it holds after the token is gone."""
    return _read().get("hlt_off")


def set_hlt_off(when: str | None) -> None:
    with _editing() as team:
        team["hlt_off"] = when


def add(role: str, display_name: str, hub: str | None = None, instance: str | None = None) -> dict[str, Any]:
    """`team add`: record a bot the user created; a display name already there is replaced. A ward bot names its
    pinned instance; no other bot has one."""
    role = BotRole(role)
    if (role == BotRole.WARD) != (instance is not None):
        raise ValidationError("a ward bot is pinned to one instance; no other bot is",
                              code="WARD_INSTANCE", hint="--instance only and always with --role ward")
    bot: dict[str, Any] = {"role": role.value, "display_name": display_name}
    if hub is not None:
        bot["hub"] = BotRole(hub).value
    if instance is not None:
        bot["instance"] = paths.validate_id(instance, "instance name")
    with _editing() as team:
        team["bots"] = [b for b in team["bots"] if b["display_name"] != display_name] + [bot]
    return show()


def remove(display_name: str) -> dict[str, Any]:
    """`team remove`: forget a bot the user deleted in Grok."""
    with _editing() as team:
        kept = [b for b in team["bots"] if b["display_name"] != display_name]
        if len(kept) == len(team["bots"]):
            raise NotFound(f"no bot named {display_name!r} in the team", code="BOT_NOT_FOUND", hint="plsi team show")
        team["bots"] = kept
    return show()
