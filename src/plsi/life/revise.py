"""`plsi revise`: a new version of one source document (a lab report re-issued, a clinic table re-shared).

Rows are matched to what the document said before by identity (kind, code or label, effective_at, specimen):
unchanged rows are skipped, changed rows are retracted with their replacement, new rows are added and rows the new
version no longer has are retracted. Writes only through EventStore; events.jsonl is never edited.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from plsi.errors import ValidationError
from plsi.events import Event, NewEvent
from plsi.life.ingest import check_document, dedupe_key, import_text, one_source, to_observation
from plsi.life.models import Observation, Origin, Retraction, item_key
from plsi.life.store import EventStore, retracted_ids
from plsi.vocab import EventType


def _identity(obs: Observation) -> tuple[Any, ...]:
    return obs.kind.value, item_key(obs), obs.effective_at.isoformat(), obs.specimen


def _content(obs: Observation) -> tuple[str, Any, Any, Any]:
    """The dedupe key without the file hash and row number, which change with every version of a document, plus
    the report's own range and flag (a re-issue may change only those)."""
    key = dedupe_key(obs.model_copy(update={"origin": Origin(kind=obs.origin.kind, document=obs.origin.document)}))
    return key, obs.ref_low, obs.ref_high, obs.flag


def _compare(rows: list[tuple[int, Observation]], events: list[Event], document: str) -> tuple[list, list, list, list[str]]:
    """(unchanged, replaced, added, removed) of the new version against the document's active observations."""
    gone = retracted_ids(events)
    before: dict[tuple[Any, ...], list[Event]] = defaultdict(list)
    for e in events:
        if e.type == EventType.OBSERVATION and e.id not in gone and e.payload.origin.document == document:
            before[_identity(e.payload)].append(e)
    unchanged, replaced, added = [], [], []
    for i, obs in rows:
        olds = before.get(_identity(obs))
        if not olds:
            added.append((i, obs))
            continue
        old = olds.pop(0)
        (unchanged if _content(old.payload) == _content(obs) else replaced).append((i, obs, old.id))
    return unchanged, replaced, added, [e.id for olds in before.values() for e in olds]


def revise(instance: str, document: str, file: str | None = None, csv: str | None = None, fhir: str | None = None,
           dry_run: bool = False) -> dict[str, Any]:
    """Apply the new version of `document` (ObservationInput JSON list, canonical CSV or FHIR Bundle; exactly one;
    a Bundle's Patient fields are left to `plsi ingest --update`). The log is read, compared and appended to under
    one lock.

    Returns {document, counts: {unchanged, replaced, added, removed, rejected}, replaced: [{old, new}], added: [id],
             removed: [id], rejected: [{index, error}], dry_run} (dry_run writes nothing; new ids are then indexes).
    """
    check_document(document)
    imported = import_text(*one_source(file=file, csv=csv, fhir=fhir))
    if imported.rejected and not dry_run:  # a rejected row would otherwise read as dropped, and be retracted
        raise ValidationError(f"{len(imported.rejected)} row(s) of the new version are invalid; fix them first",
                              code="REVISE_REJECTED", hint="the dry run lists them under rejected")
    rows = [(i, to_observation(o.model_copy(update={"origin": o.origin.model_copy(update={"document": document})})))
            for i, o in imported.rows]

    store = EventStore(instance)
    if dry_run:
        unchanged, replaced, added, removed = _compare(rows, store.events(active=False), document)
        new_ids: list[Any] = [f"index {i}" for i, _, _ in replaced] + [f"index {i}" for i, _ in added]
    else:
        with store.locked() as events:
            unchanged, replaced, added, removed = _compare(rows, events, document)
            fresh = [obs for _, obs, _ in replaced] + [obs for _, obs in added]
            written = store.append_locked(events, [NewEvent(EventType.OBSERVATION, obs, dedupe_key=dedupe_key(obs))
                                                   for obs in fresh]) if fresh else []
            new_ids = [event_id for event_id, _ in written]
            reason = f"new version of document {document}"
            retractions = [Retraction(target_event_id=old, reason=reason, replacement_event_id=new)
                           for (_, _, old), new in zip(replaced, new_ids[:len(replaced)], strict=True)]
            retractions += [Retraction(target_event_id=old, reason=f"not in the {reason}") for old in removed]
            if retractions:
                store.append_locked(events, [NewEvent(EventType.RETRACTION, r) for r in retractions])
    return {
        "document": document,
        "counts": {"unchanged": len(unchanged), "replaced": len(replaced), "added": len(added), "removed": len(removed),
                   "rejected": len(imported.rejected)},
        "replaced": [{"old": old, "new": new} for (_, _, old), new in zip(replaced, new_ids[:len(replaced)], strict=True)],
        "added": new_ids[len(replaced):],
        "removed": removed,
        "rejected": imported.rejected,
        "dry_run": dry_run,
    }
