"""What the user came to PLSI for (their own health, research, their patients; any combination), kept in
<PLSI_HOME>/purpose.json so skills and code can read it; it picks the hubs and sections of the team that are set up
(skills/shared/team), and own health is on exactly while `health` is among the purposes."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from plsi import files, keys, paths, team
from plsi.clock import now
from plsi.errors import ValidationError
from plsi.vocab import FeedbackRole, Purpose


# only a Mothership steward's machine or the Mother's own box holds these
STEWARD_KEYS = ("MOTHER_RELAY_ADMIN_KEY", "MOTHER_RELAY_INTAKE_KEY", "MOTHER_DRIVE_CREDENTIALS", "MOTHER_STORE")
PROFESSIONAL = frozenset({Purpose.RESEARCH, Purpose.PATIENTS})


def not_a_steward() -> None:
    """A steward (or the Mother) never does research or sees patients on the same account, so steward keys never
    sit next to patients' uploads or a researcher's sources. Raises STEWARD_ACCOUNT, naming the variables only."""
    if held := keys.present(STEWARD_KEYS):
        raise ValidationError(f"this account holds Mothership steward keys or settings ({', '.join(held)}); "
                              "a steward never does research or sees patients on the same account",
                              code="STEWARD_ACCOUNT",
                              hint="use a separate Grok account for professional work")


def purpose_path() -> Path:
    return paths.plsi_home() / "purpose.json"


def _converted() -> dict[str, Any] | None:
    """0.8.0 kept a role (role.json) and own health (team.json); turn them into purposes once and drop both."""
    old = paths.plsi_home() / "role.json"
    if not old.is_file():
        return None
    role, own = files.load_json(old).get("role"), team.show()["team"].get("own_health")
    found = {"individual": {Purpose.HEALTH}, "physician": {Purpose.PATIENTS} | ({Purpose.HEALTH} if own is not False else set()),
             "researcher": {Purpose.RESEARCH} | ({Purpose.HEALTH} if own is True else set())}.get(role, {Purpose.HEALTH})
    stored = _write(found)
    old.unlink()
    return stored


def _write(purposes: set[Purpose]) -> dict[str, Any]:
    stored = {"purposes": sorted(p.value for p in purposes), "set_at": now().isoformat()}
    files.atomic_write_json(purpose_path(), stored)
    if "own_health" in team.show()["team"]:
        with team.editing() as shared:
            shared.pop("own_health", None)
    return stored


def show() -> dict[str, Any]:
    """`purpose show`: the stored purposes; only `health`, with stored false, when none were set."""
    path = purpose_path()
    found = files.load_json(path) if path.is_file() else _converted()
    if found is None:
        return {"purposes": [Purpose.HEALTH.value], "stored": False}
    return {"purposes": sorted(Purpose(p).value for p in found["purposes"]), "stored": True, "set_at": found.get("set_at")}


def purposes() -> set[Purpose]:
    return {Purpose(p) for p in show()["purposes"]}


def own_health() -> bool:
    """Own health is on exactly while `health` is among the purposes."""
    return Purpose.HEALTH in purposes()


def feedback_role() -> str:
    # the feedback report's wire field `role` is checked by the Mother against individual/physician/researcher
    found = purposes()
    return (FeedbackRole.PHYSICIAN if Purpose.PATIENTS in found else
            FeedbackRole.RESEARCHER if Purpose.RESEARCH in found else FeedbackRole.INDIVIDUAL).value


def set_purposes(purpose: list[str]) -> dict[str, Any]:
    """`purpose set`: store what the user came for (at least one); research or patients is refused on a steward's
    account."""
    found = {Purpose(p) for p in purpose or []}
    if not found:
        raise ValidationError("pick at least one purpose", hint="plsi purpose set --purpose health|research|patients")
    if found & PROFESSIONAL:
        not_a_steward()
    _write(found)
    (paths.plsi_home() / "role.json").unlink(missing_ok=True)
    return show()
