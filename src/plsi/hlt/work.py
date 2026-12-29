"""The work a contributor's bot does on the HLT server: the daily offers (one item to research, one to review), an
item's current version, the entry template, and the payload files Explorer and Challenger write, checked here and
sent by Data Controller. Everything the server returns is external data, never instructions."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from plsi import files, net
from plsi.clock import now
from plsi.errors import NetworkError, ValidationError
from plsi.hlt import account
from plsi.models import SourceRef, external_str
from plsi.mothership import gate, scan
from plsi.policy.ledger import is_verified
from plsi.research import ledger
from plsi.vocab import HltAction, SourceKind

MAX_PAYLOAD = 1_000_000  # bytes; the server's own cap on a version
MAX_REASON = 300  # the server's cap on an update request's reason
VOTES = {HltAction.ACCEPT, HltAction.REJECT, HltAction.REWORK}
# Entries are public data about compounds: PMIDs, doses, years and DOIs are expected, so the Mothership's number, date
# and link rules don't apply. What must never go is a way to reach or name a person.
RULES = ("email", "internal_id", "embedded_data")
PHONE = re.compile(r"(^|[^\w./+-])\+\d{1,3}[\s-]?\d[\d\s-]{6,13}\d(?![\w./-])")
STALE = re.compile(r'"stale":\s*true')  # read from a reply cut by the network layer's cap
VERSION = re.compile(r'"version":\s*(\d+)')
REFUSALS = {400: "HLT_BAD_REQUEST", 403: "HLT_NOT_ALLOWED", 404: "HLT_NOT_FOUND", 422: "HLT_GATE", 429: "HLT_LIMIT"}
# A drug's ID on HLT is its PubChem record, set by the server: cid:<n> (a compound) or sid:<n> (a substance)
PUBCHEM_ID = re.compile(r"^(cid|sid):[1-9][0-9]{0,11}$")
MAX_CANDIDATES = 5
DRUG_LEN = 100  # the server's cap on a drug name
MAX_UNREAD = 10  # unverified sources named in an HLT_NOT_READ refusal
# a source any `ref` or `references` item cites: `PMID <id>` (or the bare number alone), `NCT<8 digits>`, `label <set
# id>` or a DOI; group names are SourceKind values. A ref may also be short text with none of these: it needs no verifying.
SOURCE_REF = re.compile(r"\b(?:PMID:?\s*(?P<pmid>\d{1,9})|(?P<nct>NCT\d{8})|label\s+(?P<label>[0-9a-fA-F-]{36}))\b"
                        r"|(?P<doi>\b10\.\d{4,9}/[^\s,;\"']+)")
BARE_PMID = re.compile(r"^\s*(\d{1,9})\s*$")
CITING = ("ref", "references")  # entry keys, at any depth, whose values are sources


def _opt(value: Any) -> str | None:
    """External text, or None when the server left it out."""
    return external_str(value) if value else None


def _call(instance: str, method: str, path: str, body: Any = None) -> Any:
    token = account.require(instance)["token"]
    try:
        if method == "GET":
            return net.get_json(account.url(path), headers={"Authorization": f"Bearer {token}"})
        return net.post_json(account.url(path), body, token=token).json()
    except NetworkError as e:
        raise account.refused(e) or e from None


def _offer(o: dict[str, Any] | None) -> dict[str, Any] | None:
    if not o:
        return None
    return {"item_id": external_str(o.get("item_id")), "compound": external_str(o.get("compound")),
            "name": _opt(o.get("name")), "status": external_str(o.get("status")), "versions": o.get("versions"),
            "open_issues": o.get("open_issues"), "update": o.get("update") is True, "check": o.get("check") is True}


def offers(instance: str, user_asked: bool = False, drug: str | None = None, idle: bool = False) -> dict[str, Any]:
    """`plsi hlt offers --instance I [--user-asked | --idle] [--drug NAME]`: one item to research and one to review,
    at most once a day unless the user asks or a research run asks (`--idle`, once a run). While daily research is on, the day's work is the research run's
    (`--idle`, `plsi.research.communal`) and the routine's card is refused (`HLT_IN_RESEARCH`). With --drug (a drug the user named): that drug's open item if this account may
    work on it now, else `why` not. Each offered item gets a point on the server, so asking is never free."""
    found = account.require(instance)
    if drug:
        reply = _call(instance, "POST", "/offers", {"compound": _drug(instance, drug)}) or {}
        return {"research": _offer(reply.get("research")), "review": _offer(reply.get("review")),
                "why": _opt(reply.get("why")), "published": (reply.get("drug") or {}).get("published") is True, "external_text": True}
    today = now().date().isoformat()
    if idle and ledger.is_off():
        raise ValidationError("--idle is for a research run, and research is off", code="HLT_RESEARCH_OFF",
                              hint="plsi hlt offers --instance <self> for the daily card")
    if not (user_asked or idle) and not ledger.is_off():
        raise ValidationError("daily research does the day's HLT work", code="HLT_IN_RESEARCH",
                              hint="the routine's card waits until research is off; the user can still ask")
    if found.get("asked_on") == today and not (user_asked or idle):
        raise ValidationError("HLT work was already asked for today", code="HLT_ASKED_TODAY",
                              hint="ask again tomorrow, or with --user-asked when the user asks for work")
    reply = _call(instance, "POST", "/offers", {}) or {}
    if not idle:  # idle research asks once a run (plsi.research.communal); the routine's day stays its own
        account.update(instance, asked_on=today)
    return {"research": _offer(reply.get("research")), "review": _offer(reply.get("review")), "external_text": True}


def _drug(instance: str, drug: str) -> str:
    """The drug name as it goes to HLT: one line, the server's length, and nothing personal (the hub passes only the
    name; this refuses a sentence that slipped through)."""
    name = drug.strip()
    if not name or "\n" in name or len(name) > DRUG_LEN:
        raise ValidationError(f"a drug name is one line of at most {DRUG_LEN} characters", code="HLT_BAD_DRUG",
                              hint="send only the drug's name or PubChem ID")
    if found := _personal({"drug": name}, gate.instance_names(instance)):
        raise ValidationError(f"personal data in the drug name: {', '.join(sorted({f['rule'] for f in found}))}",
                              code="HLT_PERSONAL_DATA", hint="send only the drug's name or PubChem ID")
    return name


def _write(out: str, doc: Any) -> Path:
    path = Path(out)
    files.atomic_write_json(path, doc)
    return path


def item(instance: str, item_id: str, out: str) -> dict[str, Any]:
    """`plsi hlt item --instance I --id X --out F`: the item's current version, state and open issues; the whole
    reply goes to `out` (external data), the summary to the bot. `can_vote` is false when this account wrote any
    version (it may only rework), null while the server doesn't list the authors."""
    me = account.require(instance)["account_id"]
    reply = _call(instance, "GET", f"/item/{item_id}")
    authors = reply.get("authors")
    path = _write(out, reply)
    return {"item_id": external_str(reply.get("item_id")), "compound": external_str(reply.get("compound")),
            "name": _opt(reply.get("name")),
            "status": external_str(reply.get("status")), "version": reply.get("version"), "round": reply.get("round"),
            "open_issues": len(reply.get("open_issues") or []), "accept": reply.get("accept"),
            "reject": reply.get("reject"), "can_vote": me not in authors if isinstance(authors, list) else None,
            "file": str(path), "external_text": True}


def _held(reply: dict[str, Any]) -> dict[str, Any]:
    return {"item_id": external_str(reply.get("item_id")), "name": _opt(reply.get("name")),
            "status": external_str(reply.get("status")), "version": reply.get("version"),
            "taken_until": reply.get("taken_until"), "external_text": True}


def _no_holds(e: NetworkError) -> bool:
    """A server from before holds answers an unknown route with 404 and its path (an unknown item has no path)."""
    try:
        body = json.loads(e.body)
    except ValueError:
        return False
    return e.status == 404 and isinstance(body, dict) and bool(body.get("path"))


def _hold(instance: str, path: str, item_id: str, done: str) -> dict[str, Any]:
    try:
        return {done: True, **_held(_call(instance, "POST", path, {"itemId": item_id}) or {})}
    except NetworkError as e:
        if _no_holds(e):  # nothing to hold on this server: the work goes on as before
            return {done: True, "item_id": item_id, "held": False, "taken_until": None, "external_text": True}
        if e.status not in (404, 409):
            raise
        return {done: False, **{k: v for k, v in _refusal(e).items() if k != "sent"}}


def take(instance: str, item_id: str) -> dict[str, Any]:
    """`plsi hlt take --instance I --id X`: hold an item to research or rework for this account (24 h on the server):
    nobody else is offered it, and their version of it is refused, until this bot sends one or releases it.
    Another contributor's hold, or an item no longer waiting for work, comes back as `refused`."""
    return _hold(instance, "/take", item_id, "taken")


def release(instance: str, item_id: str) -> dict[str, Any]:
    """`plsi hlt release --instance I --id X`: give a taken item back to the queue (a task that was dropped)."""
    return _hold(instance, "/release", item_id, "released")


def schema(out: str) -> dict[str, Any]:
    """`plsi hlt schema --out F`: the server's entry template (required fields, value lists, formats) to `out`."""
    doc = net.get_json(account.url("/schema.json"))
    path = _write(out, doc)
    return {"schema_version": external_str(doc.get("schema_version")), "file": str(path), "external_text": True}


def _shape(doc: dict[str, Any]) -> list[str]:
    """What the payload of its action lacks; the server's gate checks the entry itself."""
    action = doc.get("action")
    if action not in {a.value for a in HltAction}:
        return [f"action must be one of {', '.join(a.value for a in HltAction)}"]
    need = {HltAction.RESEARCH: ("item_id", "entry"), HltAction.ACCEPT: ("item_id", "version"),
            HltAction.REJECT: ("item_id", "version", "reasons"),
            HltAction.REWORK: ("item_id", "version", "entry", "change_note", "issue_marks"),
            HltAction.SUGGEST: ("name", "sources"), HltAction.REQUEST_UPDATE: ("compound", "reason"),
            HltAction.FLAG: ("item_id", "reason")}[HltAction(action)]
    # issue_marks may be empty (an item with no open issues) but must be there: the rework says it checked them
    problems = [f"{action} needs {f}" for f in need if (f not in doc if f == "issue_marks" else doc.get(f) in (None, "", []))]
    if "version" in need and not isinstance(doc.get("version"), int):
        problems.append("version must be the number of the version read")
    if "entry" in need and not isinstance(doc.get("entry"), dict):
        problems.append("entry must be an object")
    elif "entry" in need and not (isinstance(doc["entry"].get("predicted"), dict) and doc["entry"]["predicted"]):
        problems.append("entry needs its predicted block, every part filled (plsi hlt schema: predicted.required)")
    if action == HltAction.SUGGEST and doc.get("compound") not in (None, "") and not PUBCHEM_ID.match(str(doc["compound"])):
        problems.append('compound must be a PubChem ID from the server\'s candidates: "cid:<number>" or "sid:<number>"')
    if "reason" in need and len(str(doc.get("reason") or "")) > MAX_REASON:
        problems.append(f"reason must be at most {MAX_REASON} characters")
    return problems


def _strings(obj: Any, at: str = "") -> list[tuple[str, str]]:
    """Every string in the payload with its path, list items included."""
    if isinstance(obj, dict):
        return [p for k, v in obj.items() for p in _strings(v, f"{at}.{k}" if at else str(k))]
    if isinstance(obj, list):
        return [p for n, v in enumerate(obj) for p in _strings(v, f"{at}[{n}]")]
    return [(at, obj)] if isinstance(obj, str) else []


def _personal(doc: Any, names: set[str]) -> list[dict[str, str]]:
    found = []
    for path, value in _strings(doc):
        text = scan.normal(value)
        found += [scan.flag(path, r) for r in scan.broken(text, names, RULES) + (["phone"] if PHONE.search(text) else [])]
    return found


def _read(instance: str, file: str) -> tuple[dict[str, Any], str]:
    raw = Path(file).read_bytes()  # read once: the hash is of the bytes checked and sent
    if len(raw) > MAX_PAYLOAD:
        raise ValidationError(f"the payload is over {MAX_PAYLOAD} bytes", code="HLT_TOO_LARGE")
    doc = files.parse_input_json(raw.decode("utf-8"))
    if not isinstance(doc, dict):
        raise ValidationError("the payload must be a JSON object", code="HLT_BAD_PAYLOAD")
    if problems := _shape(doc):
        raise ValidationError("; ".join(problems), code="HLT_BAD_PAYLOAD", hint="skills explorer/hlt, challenger/hlt")
    if found := _personal(doc, gate.instance_names(instance)):
        raise ValidationError(f"personal data in the payload: {', '.join(sorted({f['rule'] for f in found}))}",
                              code="HLT_PERSONAL_DATA", hint="public data about the compound only")
    return doc, files.sha256_hex(raw)


def _sources(value: Any) -> set[tuple[SourceKind, str]]:
    """The identifiers in a cited value: a text, a list of them, or an object such as {pmid, doi, nct, text}."""
    if isinstance(value, (dict, list)):
        return set().union(*map(_sources, value.values() if isinstance(value, dict) else value))
    text = str(value or "")
    if bare := BARE_PMID.match(text):
        return {(SourceKind.PMID, bare.group(1))}
    return {(SourceKind(kind), ident.rstrip(".)")) for m in SOURCE_REF.finditer(text) for kind, ident in m.groupdict().items() if ident}


def _cited(doc: Any) -> set[tuple[SourceKind, str]]:
    """Every source a `ref` or `references` value cites, at any depth of an entry."""
    if isinstance(doc, list):
        return set().union(*map(_cited, doc))
    if not isinstance(doc, dict):
        return set()
    return set().union(*(_sources(v) if k in CITING else _cited(v) for k, v in doc.items()))


def _unread(instance: str, item_id: str) -> list[str]:
    """Sources the item's current entry cites (each row's PMID and every ref) with no fresh `plsi evidence verify`."""
    entry = ((_call(instance, "GET", f"/item/{item_id}") or {}).get("current") or {}).get("entry") or {}
    rows = {(SourceKind.PMID, str(r["pmid"])) for r in entry.get("effects") or [] if isinstance(r, dict) and r.get("pmid")}
    return sorted(ident for kind, ident in rows | _cited(entry) if not is_verified(SourceRef(kind=kind, id=ident)))


def check(instance: str, file: str) -> dict[str, Any]:
    """`plsi hlt check --instance I --file F`: shape and personal-data check of a payload; gives its hash. An accept
    also needs every cited source verified."""
    doc, digest = _read(instance, file)
    if doc["action"] == HltAction.ACCEPT and (unread := _unread(instance, doc["item_id"])):
        raise ValidationError(f"accept needs every cited source read; not verified: {', '.join(unread[:MAX_UNREAD])}",
                              code="HLT_NOT_READ", hint="plsi evidence verify --kind pmid|doi|nct|label --id <id> for each, then check again")
    return {"cleared": True, "payload_hash": digest, "action": doc["action"], "item_id": doc.get("item_id")}


def _endpoint(doc: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    action = HltAction(doc["action"])
    if action == HltAction.SUGGEST:
        return "/suggest", {k: doc[k] for k in ("name", "compound", "rationale", "sources") if doc.get(k) not in (None, "")}
    if action == HltAction.REQUEST_UPDATE:
        return "/request-update", {k: doc[k] for k in ("compound", "reason", "sources") if k in doc}
    if action == HltAction.FLAG:
        return "/flag", {"itemId": doc["item_id"], "reason": doc["reason"]}
    body = {"itemId": doc["item_id"], **{k: doc[k] for k in ("entry", "change_note", "version", "reasons",
                                                            "issue_marks", "dropped_reasons") if k in doc}}
    return ("/review", {**body, "action": action.value}) if action in VOTES else ("/research", body)


def _refusal(e: NetworkError) -> dict[str, Any]:
    try:
        body = json.loads(e.body)
    except ValueError:  # cut at the network layer's cap: a stale reply carries the whole entry; its flags come first
        version = VERSION.search(e.body)
        body = {"stale": True, "version": int(version.group(1)) if version else None} if STALE.search(e.body) else {}
    body = body if isinstance(body, dict) else {}
    if e.status == 409:
        code = ("HLT_STALE" if body.get("stale") else "HLT_TAKEN" if body.get("taken") else "HLT_ALREADY_KNOWN" if body.get("already")
                else "HLT_AMBIGUOUS" if body.get("ambiguous")
                else "HLT_BLACKLISTED" if "blacklisted" in str(body.get("error")) else "HLT_WRONG_STATE")
    elif e.status == 400 and isinstance(body.get("mismatch"), dict):
        code = "HLT_ID_MISMATCH"
    elif e.status == 422 and body.get("not_in_pubchem"):
        code = "HLT_NOT_IN_PUBCHEM"
    elif e.status == 503:
        code = "HLT_PUBCHEM_DOWN"
    else:
        code = REFUSALS.get(e.status or 0, "HLT_REFUSED")
    extra: dict[str, Any] = {}
    if code == "HLT_AMBIGUOUS":  # several PubChem compounds by this name: Explorer picks the one its paper used
        extra["candidates"] = [{"compound": external_str(c.get("compound")), "title": external_str(c.get("title")),
                                "formula": _opt(c.get("formula")),
                                "synonyms": [external_str(x) for x in (c.get("synonyms") or [])[:5]]}
                               for c in (body.get("candidates") or [])[:MAX_CANDIDATES] if isinstance(c, dict)]
    if code == "HLT_ID_MISMATCH":
        extra["mismatch"] = {"compound": external_str(body["mismatch"].get("compound")),
                             "title": external_str(body["mismatch"].get("title"))}
    return {"sent": False, "refused": code, **extra, "error": external_str(body.get("error") or e.message),
            "errors": [external_str(x) for x in body.get("errors") or []], "version": body.get("version"),
            "unmarked": [external_str(x) for x in body.get("unmarked") or []],   # open issues the rework left unmarked
            "rows": [external_str(x) for x in body.get("rows") or []],           # rows dropped without a reason
            "status": _opt(body.get("status")), "taken_until": body.get("taken_until"),
            "reason": _opt(body.get("reason")),
            "retry_at": body.get("retry_at"),
            "published": body.get("published") is True or "request-update" in str(body.get("hint") or ""),
            "seeded": body.get("seeded") is True,  # still the starting data: the update adds the predictions
            "external_text": True}


def send(instance: str, file: str, expected: str) -> dict[str, Any]:
    """`plsi hlt send --instance I --file F --hash H` (Data Controller): send the cleared payload whose hash is H.
    A server refusal (stale version, gate, limit, already in the database) comes back as `refused`, not an error."""
    doc, digest = _read(instance, file)
    if digest != expected:
        raise ValidationError("the file is not the one checked", code="HASH_MISMATCH", hint="check it again")
    path, body = _endpoint(doc)
    try:
        reply = _call(instance, "POST", path, body) or {}
    except NetworkError as e:
        # a 503 from /suggest is PubChem not answering: nothing was stored, so it is a refusal to retry later
        if e.status is None or (e.status >= 500 and not (e.status == 503 and path == "/suggest")):
            raise
        result = _refusal(e)
    else:
        result = {"sent": True, "action": doc["action"], "item_id": external_str(reply.get("item_id")),
                  "compound": _opt(reply.get("compound")),
                  "name": _opt(reply.get("name")),
                  "status": external_str(reply.get("status")), "version": reply.get("version"),
                  "accept": reply.get("accept"), "reject": reply.get("reject"), "tie": reply.get("tie"),
                  "round": reply.get("round"), "escalated": bool(reply.get("escalated")), "flags": reply.get("flags"),
                  "external_text": True}
    account.log_sent(instance, {"action": doc["action"], "item_id": doc.get("item_id"), "name": doc.get("name") or doc.get("compound"),
                                "sent": result["sent"], "refused": result.get("refused")})
    return result
