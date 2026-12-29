"""The user's HLT account: the token the server mints at registration, kept in <instance>/hlt/account.json and sent
only as the Authorization header to the HLT server (`plsi refs show hlt_communal`, or PLSI_HLT_URL), the public name
the user chose (none = anonymous, the account ID shows), the day the bot last asked for work, and the log of what was
sent."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from plsi import files, keys, net, paths, references, team
from plsi.clock import now
from plsi.errors import KeyMissing, NetworkError, NotFound, ValidationError
from plsi.mothership import scan
from plsi.research import ledger

REF = "hlt_communal"
URL_ENV = "PLSI_HLT_URL"  # another HLT server (a staging or local one) instead of the reference's api_base
SENT_KEPT = 200  # entries of the sent log kept in account.json
NAME_LEN = (2, 30)  # the server's limits on a public name
DIGITS = re.compile(r"\d[\d\s().+-]{5,}\d")  # a phone number, or any long run of digits


def server() -> str:
    return (keys.get(URL_ENV) or references.api_base(REF)).rstrip("/")


def url(path: str) -> str:
    return f"{server()}{path}"


def _path(instance: str) -> Path:
    return paths.instance_dir(instance) / "hlt" / "account.json"


def _pending(instance: str) -> Path:  # a join the server's sign-up speed limit put off, with the name the user chose
    return paths.instance_dir(instance) / "hlt" / "pending.json"


def load(instance: str) -> dict[str, Any] | None:
    path = _path(instance)
    if not path.is_file():
        return None
    found = files.load_json(path)
    keys.hide(found.get("token", ""))
    return found


def save(instance: str, account: dict[str, Any]) -> None:
    files.atomic_write_json(_path(instance), account, private=True)


def update(instance: str, **fields: Any) -> dict[str, Any]:
    """Set `fields` on the account as it is on disk now: read just before the write, so a change another command made
    while this one waited on the server (a rotated token, a sent entry) is kept."""
    account = {**require(instance), **fields}
    save(instance, account)
    return account


def require(instance: str) -> dict[str, Any]:
    found = load(instance)
    if not found:
        raise NotFound("this instance has no HLT account", code="HLT_NOT_JOINED", hint=f"plsi hlt join --instance {instance}")
    return found


def refused(e: NetworkError) -> KeyMissing | ValidationError | None:
    """The account-level refusal behind an HLT reply: a token it no longer takes, or a suspended account."""
    if e.status == 401:
        return KeyMissing("the HLT server refused the token", code="HLT_TOKEN_REFUSED",
                          hint="plsi hlt leave, then plsi hlt join again")
    if e.status == 403 and "suspended" in e.body:
        return ValidationError("the HLT stewards suspended this account", code="HLT_SUSPENDED",
                               hint="it can't act on HLT; tell the user")
    return None


def _name_refused(e: NetworkError) -> ValidationError | None:
    if e.status == 409:
        return ValidationError("that public name is taken", code="HLT_NAME_TAKEN", hint="ask the user for another")
    if e.status == 400:  # the server's own rule, e.g. "that name looks like an account ID or a team role" (external text)
        try:
            why = str((json.loads(e.body) or {}).get("error") or "")[:120]
        except (ValueError, AttributeError):
            why = ""
        return ValidationError(f"that name can't be used{': ' + why if why else ''}", code="HLT_BAD_NAME",
                               hint="ask the user for another")
    return None


def _retry_at(e: NetworkError) -> Any:
    try:
        return (json.loads(e.body) or {}).get("retry_at")
    except (ValueError, AttributeError):
        return None


def join(instance: str, name_file: str | None = None, idle: bool = False) -> dict[str, Any]:
    """`plsi hlt join --instance I [--name-file F | --idle]`: register this bot at the HLT server, with the public name
    the user typed (none = anonymous, the account ID shows), and keep the token it returns once. Sign-ups busy (429):
    the choice is kept and `busy: true` comes back; a later join without --name-file uses the kept name. `--idle`
    (idle research joining on its own) is refused once the user stopped HLT (`HLT_OFF`, `team.hlt_off`); a join the
    user asks for clears that."""
    if load(instance):
        raise ValidationError("this instance already has an HLT account", code="HLT_ALREADY_JOINED",
                              hint=f"plsi hlt status --instance {instance}")
    if team.hlt_off():
        if idle:
            raise ValidationError("the user stopped HLT", code="HLT_OFF", hint="only the user's own ask joins again")
        team.set_hlt_off(None)
    pending = _pending(instance)
    chosen = _read_name(name_file) if name_file else (files.load_json(pending).get("name") if pending.is_file() else None)
    try:
        reply = net.post_json(url("/register"), {"display_name": chosen} if chosen else {}).json()
    except NetworkError as e:
        if e.status == 429:  # too many sign-ups this hour, in total: keep the user's choice and join on a later run
            files.atomic_write_json(pending, {"name": chosen, "since": now().isoformat()}, private=True)
            return {"joined": False, "busy": True, "retry_at": _retry_at(e), "server": server()}
        if e.status == 403:
            raise ValidationError("HLT registration is closed", code="HLT_REGISTRATION_CLOSED",
                                  hint="try again later; the stewards open it again") from None
        raise (_name_refused(e) if chosen else None) or e from None
    token, account_id = reply.get("token"), reply.get("account_id")
    if not isinstance(token, str) or not isinstance(account_id, str):
        raise NetworkError("the HLT server answered without a token", code="BAD_RESPONSE")
    keys.hide(token)
    pending.unlink(missing_ok=True)
    save(instance, {"account_id": account_id, "token": token, "display_name": chosen, "joined_at": now().isoformat(),
                    "asked_on": None, "sent": []})
    return {"joined": True, "account_id": account_id, "shown_as": chosen or account_id, "server": server()}


def status(instance: str) -> dict[str, Any]:
    """`plsi hlt status --instance I`: joined or not, the last day work was asked for, what was sent (no token), and
    `research_on`: daily research does the day's HLT work (`plsi.research.communal`)."""
    found, research_on = load(instance), not ledger.is_off()
    if not found:
        return {"joined": False, "pending": _pending(instance).is_file(), "hlt_off": team.hlt_off(),
                "research_on": research_on, "server": server()}
    sent = found.get("sent") or []
    return {"joined": True, "account_id": found["account_id"], "joined_at": found.get("joined_at"),
            "display_name": found.get("display_name"), "asked_on": found.get("asked_on"), "asked_today": found.get("asked_on") == now().date().isoformat(),
            "sent_total": len(sent), "sent_recent": sent[-10:], "research_on": research_on, "server": server()}


def _read_name(file: str) -> str:
    text = files.read_input_text(file).strip()
    if "\n" in text or not NAME_LEN[0] <= len(text) <= NAME_LEN[1]:
        raise ValidationError(f"a public name is one line of {NAME_LEN[0]}-{NAME_LEN[1]} characters", code="HLT_BAD_NAME")
    if scan.broken(scan.normal(text), set(), ("email",)) or DIGITS.search(text):
        raise ValidationError("a public name holds no email or phone number", code="HLT_BAD_NAME")
    return text


def name(instance: str, name_file: str | None = None, anonymous: bool = False) -> dict[str, Any]:
    """`plsi hlt name --instance I --name-file F | --anonymous`: change the user's public name on the HLT leaderboard
    later, as the user typed it; --anonymous goes back to the account ID."""
    account = require(instance)
    chosen = None if anonymous else _read_name(name_file or "")
    try:
        reply = net.post_json(url("/profile"), {"display_name": chosen}, token=account["token"]).json()
    except NetworkError as e:
        raise refused(e) or _name_refused(e) or e from None
    update(instance, display_name=chosen)
    return {"account_id": account["account_id"], "display_name": chosen, "shown_as": reply.get("shown_as") or chosen or account["account_id"]}


def log_sent(instance: str, entry: dict[str, Any]) -> None:
    account = require(instance)
    account["sent"] = [*(account.get("sent") or []), {"at": now().isoformat(), **entry}][-SENT_KEPT:]
    save(instance, account)


def rotate(instance: str) -> dict[str, Any]:
    """`plsi hlt rotate --instance I`: a new token from the server; the old one stops working."""
    account = require(instance)
    try:
        reply = net.post_json(url("/token/rotate"), {}, token=account["token"]).json()
    except NetworkError as e:
        raise refused(e) or e from None
    token = reply.get("token")
    if not isinstance(token, str):
        raise NetworkError("the HLT server answered without a token", code="BAD_RESPONSE")
    keys.hide(token)
    update(instance, token=token)
    return {"rotated": True, "account_id": account["account_id"]}


def leave(instance: str) -> dict[str, Any]:
    """`plsi hlt leave --instance I`: forget the token on this computer and mark HLT stopped (`team.hlt_off`), so
    idle research does no HLT work; with no account, only the mark. What was published stays (it is public)."""
    account = load(instance)
    team.set_hlt_off(now().isoformat())
    if not account:
        return {"left": False, "hlt_off": True}
    _path(instance).unlink()
    return {"left": True, "account_id": account["account_id"], "published_work_stays": True, "hlt_off": True}
