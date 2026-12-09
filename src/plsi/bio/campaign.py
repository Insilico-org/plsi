"""`plsi bio campaign check`: a long unwatched job's charter against one check-in's status. Each stop rule is a frozen
comparison on one status value; a value the status lacks fires the rule (an unread check is not a pass). A follow-on
is allowed only when the charter marks it `go`, before the user left; anything else is refused, so a check-in never
takes a step nobody approved."""

from __future__ import annotations

import json
import operator
from pathlib import Path
from typing import Any

from plsi.bio.flags import raise_flag
from plsi.errors import GateFailed, NotFound, ValidationError
from plsi.vocab.bio import BioRule, FollowOn

OPS = {"<": operator.lt, "<=": operator.le, ">": operator.gt, ">=": operator.ge, "==": operator.eq, "!=": operator.ne}


def _json(path: str) -> dict[str, Any]:
    p = Path(path)
    if not p.is_file():
        raise NotFound(f"no file {p}", hint="pass the path of a JSON file on this computer")
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise ValidationError(f"{p.name} is not JSON: {e}", code="BAD_TABLE") from None
    if not isinstance(doc, dict):
        raise ValidationError(f"{p.name} is not a JSON object", code="BAD_TABLE")
    return doc


def check(charter: str, status: str, follow_on: str | None = None) -> dict[str, Any]:
    """`charter`: {"stop_rules": [{"name", "value" (a status key), "op", "limit"}], "follow_ons": {name: go|ask|never,
    or {"mark": ..., "ceiling": "..."}}}. `status`: {key: number} from this check-in's fixed command set."""
    rules, marks, now, flags = _json(charter).get("stop_rules"), _json(charter).get("follow_ons") or {}, _json(status), []
    if not isinstance(rules, list) or not rules:
        raise ValidationError("the charter has no stop_rules", code="BAD_TABLE",
                              hint="each with name, value (a status key), op and limit, frozen before launch")
    fired, held = [], []
    for n, rule in enumerate(rules):
        if not isinstance(rule, dict) or rule.get("op") not in OPS or not {"name", "value", "limit"} <= set(rule):
            raise ValidationError(f"stop rule {n} needs name, value, op ({' '.join(OPS)}) and limit", code="BAD_TABLE")
        seen = now.get(rule["value"])
        if not isinstance(seen, (int, float)) or isinstance(seen, bool):
            fired.append({"rule": rule["name"], "value": rule["value"], "seen": seen, "why": "not in the status"})
        elif OPS[rule["op"]](seen, rule["limit"]):
            fired.append({"rule": rule["name"], "value": rule["value"], "seen": seen, "why": f"{rule['op']} {rule['limit']}"})
        else:
            held.append(rule["name"])
    if fired:
        raise_flag(flags, BioRule.STOP_RULE_FIRED, "; ".join(f"{f['rule']}: {f['why']}" for f in fired))
    out: dict[str, Any] = {"stop_rules": len(rules), "fired": fired, "clear": held,
                           "then": "report the fired rules first, change nothing on the machine, wait for the user"
                           if fired else "report: alive, advancing, nothing new, unless the log says otherwise",
                           "flags": flags}
    if follow_on is not None:
        entry = marks.get(follow_on)
        mark = entry.get("mark") if isinstance(entry, dict) else entry
        if mark not in tuple(FollowOn):
            mark = FollowOn.ASK.value  # not in the charter: nobody approved it
        if fired or mark != FollowOn.GO:
            raise GateFailed([{"path": f"follow_ons.{follow_on}", "rule": "not_go"}],
                             f"follow-on {follow_on!r} is {mark}" + (" and a stop rule fired" if fired else ""))
        out["follow_on"] = {"name": follow_on, "mark": mark,
                            "ceiling": entry.get("ceiling") if isinstance(entry, dict) else None}
    return out
