"""The research week, for the weekly report: what daily research spent and did in the last days, across every
project, and what it contributed to the communal projects. Code counts and lists, the Health Orchestrator says it
in plain words.

- `on`, `share` (the day's target), `ceiling` and `spent` (this week, in percent of the user's weekly usage).
- `moves` worked and `conjectures` tried (hypotheses the moves created), with how many hold up so far (`supported`
  or `thin`) and how many were refuted, and `findings` added.
- `topics`: each topic worked this week, the user's own research: its title, question, whether it came from the
  user's record or case (`personal`), moves, conjectures tried and holding, and where it stands.
- `for_you`: the hypotheses that hold up in topics from the user's own record or case (`PERSONAL_SOURCES`), with
  their topic and question: what research found relevant for the user.
- `hlt` (added by the weekly report from the user's HLT account): each drug sent to HLT this week and what was
  done, whether idle research or the user's own pick did it.

`blocks` turns both lists into one table, "What research worked on this week"."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from plsi.report import Block, table
from plsi.research import ledger, store
from plsi.research.verdict import verdicts
from plsi.vocab import BlockIcon
from plsi.vocab.hlt import HltAction
from plsi.vocab.research import PERSONAL_SOURCES, ResearchNodeKind, ResearchStatus, ResearchVerdict

_HOLDS = (ResearchVerdict.SUPPORTED, ResearchVerdict.THIN)
_STANDS: dict[str, str] = {ResearchStatus.ACTIVE: "in progress", ResearchStatus.DONE: "answered",
                           ResearchStatus.PARKED: "paused"}
_DONE: dict[str, str] = {HltAction.RESEARCH: "researched it", HltAction.ACCEPT: "reviewed it: accepted",
         HltAction.REJECT: "reviewed it: sent back with fixes", HltAction.REWORK: "updated it",
         HltAction.SUGGEST: "proposed it", HltAction.REQUEST_UPDATE: "asked for an update",
         HltAction.FLAG: "flagged it as not belonging"}


def week(today: date, days: int = 7) -> dict[str, Any]:
    since = (today - timedelta(days=days)).isoformat()
    budget = ledger.state()
    out: dict[str, Any] = {"on": not ledger.is_off(), "share": float(budget.get("share_of_day") or 0.0),
                           "ceiling": ledger.ceiling(budget), "spent": round(ledger.week_spent(budget, today.isoformat()), 2),
                           "moves": 0, "conjectures": 0, "holding": 0, "refuted": 0, "findings": 0, "topics": [],
                           "for_you": []}
    for directory in store.project_dirs():
        for name in store.list_topics(directory):
            graph = store.load(name)
            lines = [line for line in store.read_log(graph) if line.get("move") and str(line.get("day") or "") > since]
            if not lines:
                continue
            created = {n for line in lines for n in (line.get("change") or {}).get("created") or []}
            kinds = {n: graph.nodes[n].get("kind") for n in created if n in graph.nodes}
            tried = [n for n, k in kinds.items() if k == ResearchNodeKind.HYPOTHESIS]
            held = verdicts(graph)
            holding = sum(held.get(n) in _HOLDS for n in tried)
            personal = (graph.topic.get("source") or {}).get("kind") in {s.value for s in PERSONAL_SOURCES}
            title = graph.topic.get("title") or graph.name
            out["moves"] += len(lines)
            out["conjectures"] += len(tried)
            out["holding"] += holding
            out["refuted"] += sum(held.get(n) == ResearchVerdict.REFUTED for n in tried)
            out["findings"] += sum(k == ResearchNodeKind.FINDING for k in kinds.values())
            out["topics"].append({"topic": title, "question": graph.topic.get("question_in_chief"), "personal": personal,
                                  "moves": len(lines), "conjectures": len(tried), "holding": holding,
                                  "stands": _STANDS.get(str(graph.topic.get("status")), "in progress")})
            if personal:
                out["for_you"] += [{"topic": title, "question": graph.topic.get("question_in_chief"),
                                    "hypothesis": graph.nodes[n].get("title") or n, "verdict": held[n]}
                                   for n in tried if held.get(n) in _HOLDS]
    return out


def hlt_sent(account: dict[str, Any] | None, today: date, days: int = 7) -> list[dict[str, Any]]:
    """The drugs this HLT account sent in the last `days` (`plsi.hlt.account`'s sent log), one line per send."""
    since = (today - timedelta(days=days)).isoformat()
    return [{"drug": e.get("name") or "a drug", "done": _DONE.get(str(e.get("action")), str(e.get("action"))), "at": e["at"][:10]}
            for e in (account or {}).get("sent") or [] if e.get("sent") and str(e.get("at") or "") > since]


def blocks(research: dict[str, Any]) -> list[Block]:
    """One table of the week's research: the user's topics, then the HLT contributions."""
    rows = [[t["topic"], "Your question" if t["personal"] else "Your research",
             f"{t['stands']}: {t['moves']} step{'s' if t['moves'] != 1 else ''}"
             + (f", {t['holding']} of {t['conjectures']} ideas hold up so far" if t["conjectures"] else "")]
            for t in research["topics"]]
    rows += [[h["drug"], "HLT, the community encyclopedia", h["done"]] for h in research.get("hlt") or []]
    if not rows:
        return []
    return [table("What research worked on this week", ["Topic", "For", "This week"], rows, BlockIcon.NOTE)]
