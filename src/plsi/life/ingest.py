"""`plsi ingest` and `plsi retract`. No network calls; writes only through EventStore."""

from __future__ import annotations

import contextlib
import re
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any

from plsi import clock, extensions
from plsi.errors import NotFound, UsageError, ValidationError, violation
from plsi.events import Event, NewEvent
from plsi.files import (
    canonical_json,
    decode_input,
    load_json,
    parse_input_json,
    read_input_bytes,
    sha256_file,
    sha256_hex,
)
from plsi.life import apple, importers, reconcile
from plsi.life.methylation import from_methylation
from plsi.life.models import (
    DOCUMENT_RE,
    Observation,
    ObservationInput,
    Retraction,
    RetractionInput,
    item_key,
)
from plsi.life.normalize import normalize_unit
from plsi.life.store import EventStore, retracted_ids
from plsi.models import parse
from plsi.vocab import EventType, OriginKind


def check_document(document: str) -> None:
    """Refuse a document id that is not a stable id (such as the Drive file id), never a file name."""
    if not re.match(DOCUMENT_RE, document):
        raise ValidationError(f"invalid document id: {document!r}", hint="a stable id such as the Drive file id; never a file name")


def dedupe_key(obs: ObservationInput) -> str:
    """sha256 hex of canonical_json({kind, code or lower(original_text), effective_at, value fields, normalized unit,
    specimen, fasting, clinical_status, effective_end}; a yes/no word as text counts as value_bool): the same value of
    the same test at the same time is one reading whatever file it came from (a re-exported report has a new hash); a
    real second reading sets `repeat`.
    Ingest recomputes it from stored payloads, so a change here applies to existing events too."""
    d, (system, code) = obs.model_dump(mode="json"), item_key(obs)
    if d["value_bool"] is None and (flag := importers.CSV_BOOL.get((d["value_text"] or "").strip().lower())) is not None:
        d["value_bool"], d["value_text"] = flag, None  # "negative" as text and as a yes/no are one reading
    return sha256_hex(canonical_json({
        "kind": d["kind"],
        "code": {"system": system, "code": code} if obs.code else code,
        **{k: d[k] for k in ("effective_at", "value_quantity", "value_text", "value_bool", "value_comparator", "specimen", "fasting")},
        "unit": normalize_unit(obs.unit),
        "clinical_status": d.get("clinical_status"),
        "effective_end": d.get("effective_end"),
    }))


def to_observation(obs: ObservationInput) -> Observation:
    """Stored form: unit_original as printed (`unit_printed` when a reading was chosen for it), unit UCUM-syntax-
    normalized; the value is never converted."""
    return Observation.model_validate({**{k: v for k, v in obs.dump().items() if k != "unit_printed"},
                                       "unit": normalize_unit(obs.unit), "unit_original": obs.unit_printed or obs.unit})


def read_source(path: str) -> tuple[str, str]:
    """(utf-8 text, sha256 hex of the raw bytes) of an input file ('-' = stdin). A genome file PLSI cannot read is
    refused as UNSUPPORTED_FORMAT."""
    data = read_input_bytes(path)
    if kind := importers.unsupported_format(data, path):
        raise ValidationError(f"{kind}: PLSI has no importer for it", code="UNSUPPORTED_FORMAT", hint=importers.UNSUPPORTED_HINT)
    return decode_input(data), sha256_hex(data)


def one_source(**given: str | None) -> tuple[str, str]:
    """(flag, path) of the one source given, else USAGE naming every flag."""
    sources = [(k, v) for k, v in given.items() if v is not None]
    if len(sources) != 1:
        raise UsageError("give exactly one of " + ", ".join(f"--{k}" for k in given))
    return sources[0]


def import_text(source: str, path: str) -> importers.Imported:
    """Read a text source ('-' = stdin) with its importer: `file` an ObservationInput JSON list, `fhir` a Bundle,
    `csv` the canonical CSV, `apple_medications` the Grok iPhone app's Apple Health medications read (the sources
    `plsi ingest` and `plsi revise` share)."""
    text, sha = read_source(path)
    if source == "file":
        return importers.from_json(text)
    if source == "fhir":
        return importers.from_fhir(parse_input_json(text), sha)
    if source == "apple_medications":
        return apple.medications(parse_input_json(text), sha)
    return importers.from_csv(text, sha)


def _from_extension(ext_id: str, path: str) -> importers.Imported:
    """Run an importer extension; its items get origin {kind: extension, file_sha256} unless they set one."""
    data = read_input_bytes(path)
    items = extensions.importer(ext_id)(data)
    if not isinstance(items, list):
        raise ValidationError(f"importer {ext_id} must return a list of ObservationInput dicts")
    origin = {"kind": OriginKind.EXTENSION.value, "file_sha256": sha256_hex(data)}
    return importers.Imported.from_items([{**item, "origin": item.get("origin") or origin} if isinstance(item, dict) else item for item in items])


def _plan(rows: list[tuple[int, Observation]], events: list[Event],
          ) -> tuple[list[tuple[int, Observation, str]], list[str | int], list[dict[str, Any]]]:
    """(fresh rows, duplicates, conflicts) against the log `events`, read once: duplicates by dedupe_key, then the
    reconcile step (plsi.life.reconcile) over the fresh rows."""
    gone = retracted_ids(events)
    recorded = [e for e in events if e.type == EventType.OBSERVATION and e.id not in gone]
    seen: dict[str, str | int] = {dedupe_key(e.payload): e.id for e in recorded}  # keys recomputed from stored payloads
    fresh: list[tuple[int, Observation, str]] = []
    dupes: list[str | int] = []  # an event id, or a position in fresh (same-file repeat)
    for i, obs in rows:
        key = dedupe_key(obs)
        if not obs.repeat and key in seen:
            dupes.append(seen[key])
        else:
            seen.setdefault(key, len(fresh))
            fresh.append((i, obs, key))
    return fresh, dupes, reconcile.conflicts(recorded, [obs for _, obs, _ in fresh])


def _replacing(conflicts: list[dict[str, Any]], replace: list[str], fresh: list[tuple[int, Observation, str]],
               dry_run: bool) -> dict[str, int]:
    """{recorded event id to retract: position in `fresh` of the row that replaces it}. Every --replace id must be a
    recorded event a new row conflicts with; a conflict with a recorded event no --replace names is INGEST_CONFLICT
    (a dry run lists it and goes on). Conflicts between rows of this input are reported only."""
    blocking = [c for c in conflicts if isinstance(c["with"], str)]
    if stray := sorted(set(replace) - {c["with"] for c in blocking}):
        raise ValidationError(f"--replace names events no new row conflicts with: {', '.join(stray)}",
                              code="REPLACE_NOT_IN_CONFLICT", hint="the dry run lists the conflicts")
    if (open_ := [c for c in blocking if c["with"] not in replace]) and not dry_run:
        raise ValidationError(f"{len(open_)} new row(s) conflict with recorded events", code="INGEST_CONFLICT",
                              hint="--replace <event id> retracts a recorded event for the new row; or drop the row",
                              violations=[{**violation(f"index {fresh[c['row']][0]}", f"ingest.conflict_{c['kind']}",
                                                       f"conflicts with {c['with']} ({c['kind']})"),
                                           "event_id": c["with"]} for c in open_])
    out: dict[str, int] = {}
    for c in blocking:
        if c["with"] in replace:
            out.setdefault(c["with"], c["row"])
    return out


def _shown(c: dict[str, Any], fresh: list[tuple[int, Observation, str]]) -> dict[str, Any]:
    """A conflict as ingest returns it: the rows by their source index ("index <n>" for one of this input)."""
    other = c["with"] if isinstance(c["with"], str) else f"index {fresh[c['with']][0]}"
    return {"index": fresh[c["row"]][0], "with": other, **{k: v for k, v in c.items() if k not in ("row", "with")}}


def ingest(
    instance: str,
    file: str | None = None,
    fhir: str | None = None,
    csv: str | None = None,
    methylation: str | None = None,
    ext: str | None = None,
    apple_medications: str | None = None,
    input: str | None = None,  # noqa: A002 - CLI dest name
    sample: str | None = None,
    effective_at: datetime | None = None,
    update: bool = False,
    document: str | None = None,
    replace: list[str] | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Validate, normalize unit strings, assign ids and append observations (exactly one source; '-' = stdin).

    Returns {counts: {accepted, duplicate, rejected}, accepted: [event_id], duplicates: [event_id],
             rejected: [{index, error}], conflicts: [{index, with, kind, coordinate?, month?}], replaced: [{old, new}],
             warnings: ["UNCODED: <index>", "CONFLICT: <index>", "FUTURE: <index>", ...], dropped_columns?,
             subject_updated?}
    (dry_run writes nothing; accepted and new then hold indexes). document: stamped on every row's origin, so a later
    `plsi revise --document` can take the next version of the same source. A row that conflicts with a recorded
    event (plsi.life.reconcile) is refused, with everything else, as INGEST_CONFLICT unless `replace` names that
    event: it is then retracted, with the row as its replacement, under the lock the append holds.
    """
    source, path = one_source(file=file, fhir=fhir, csv=csv, methylation=methylation, ext=ext,
                              apple_medications=apple_medications)
    if (ext is None) != (input is None):
        raise UsageError("--ext and --input go together")
    if document is not None:
        check_document(document)
    replace = replace or []
    if len(set(replace)) != len(replace):
        raise ValidationError("an event id is listed twice in --replace", code="DUPLICATE_TARGET")
    store = EventStore(instance)
    result: dict[str, Any] = {}
    if source == "methylation":
        artifact = Path(path)
        if not artifact.is_file():
            raise NotFound(f"input file not found: {artifact.name}", code="FILE_NOT_FOUND")
        # a dry run writes the artifact to a throwaway dir
        with tempfile.TemporaryDirectory() if dry_run else contextlib.nullcontext(store.dir) as target:
            imported = from_methylation(artifact, Path(target), sample, sha256_file(artifact), effective_at)
    elif source == "ext":
        imported = _from_extension(path, input)  # type: ignore[arg-type]
    else:
        imported = import_text(source, path)
        if source == "csv":
            result["dropped_columns"] = imported.dropped_columns

    if document is not None:
        imported.rows = [(i, o.model_copy(update={"origin": o.origin.model_copy(update={"document": document})}))
                         for i, o in imported.rows]
    rows = [(i, to_observation(o)) for i, o in imported.rows]
    now = clock.now()
    warnings = list(imported.warnings) + [f"UNCODED: {i}" for i, o in rows if o.code is None]
    # a date without a time is stored at 12:00 UTC, so a value dated today stays out of the state until then
    warnings += [f"FUTURE: {i}" for i, o in rows if o.effective_at > now]

    if dry_run:
        fresh, dupes, conflicts = _plan(rows, store.events(active=False))
        retracting = _replacing(conflicts, replace, fresh, dry_run=True)
        ids: list[str] = [f"index {i}" for i, _, _ in fresh]
        accepted: list[Any] = [i for i, _, _ in fresh]
    else:  # the log is read once, under the lock that the append holds too, so a concurrent ingest cannot slip in
        with store.locked() as events:
            fresh, dupes, conflicts = _plan(rows, events)
            retracting = _replacing(conflicts, replace, fresh, dry_run=False)
            written = store.append_locked(events, [NewEvent(EventType.OBSERVATION, obs, dedupe_key=key, dedupe=not obs.repeat)
                                                   for _, obs, key in fresh]) if fresh else []
            ids = [event_id for event_id, _ in written]
            if retracting:
                store.append_locked(events, [NewEvent(EventType.RETRACTION, Retraction(
                    target_event_id=old, reason=f"replaced at ingest by {ids[n]}", replacement_event_id=ids[n]))
                    for old, n in retracting.items()])
        accepted = [event_id for event_id, created in written if created]
        dupes.sort(key=lambda d: isinstance(d, int))  # log duplicates first, then same-file repeats
        dupes += [event_id for event_id, created in written if not created]
    if imported.subject and not dry_run:
        _, changed = store.update_subject(**imported.subject, update=update)
        result["subject_updated"] = changed
    conflicts = [_shown(c, fresh) for c in conflicts]
    warnings += [f"CONFLICT: {c['index']}" for c in conflicts]
    duplicates = [ids[d] if isinstance(d, int) else d for d in dupes]
    return {
        "counts": {"accepted": len(accepted), "duplicate": len(duplicates), "rejected": len(imported.rejected)},
        "accepted": accepted,
        "duplicates": duplicates,
        "rejected": imported.rejected,
        "conflicts": conflicts,
        "replaced": [{"old": old, "new": ids[n]} for old, n in retracting.items()],
        "warnings": warnings,
        "dry_run": dry_run,
        **result,
    }


def retract(instance: str, file: str, event_id: str | None = None, events_file: str | None = None,
            replacement: str | None = None, dry_run: bool = False) -> dict[str, Any]:
    """Append a Retraction of `event_id`, or of every id in `events_file` (one per line; blank lines and # comments
    skipped), with the reason from RetractionInput in `file`. One read of the log and one append under one lock,
    however many ids: all are checked first, and one bad id writes nothing; dry_run checks and writes nothing.

    replacement: ONE ObservationInput JSON (with --event only), appended first; its id goes into
    replacement_event_id. Retraction events cannot be retracted; a retracted target raises ALREADY_RETRACTED.
    Retracting a plan event makes Policy treat its unscored predictions as void. Events are never edited.
    """
    if (event_id is None) == (events_file is None):
        raise UsageError("give exactly one of --event, --events-file")
    if replacement is not None and events_file is not None:
        raise UsageError("--replacement goes with --event, not --events-file")
    reason = parse(RetractionInput, load_json(file), "retraction").reason
    if events_file is not None:
        text, _ = read_source(events_file)
        targets = [line.strip() for line in text.splitlines() if line.strip() and not line.lstrip().startswith("#")]
        if not targets:
            raise UsageError(f"no event ids in {Path(events_file).name}")
    else:
        targets = [event_id]  # type: ignore[list-item]
    new = None
    if replacement is not None:
        obs = to_observation(parse(ObservationInput, load_json(replacement), "replacement observation"))
        new = (obs, dedupe_key(obs))
    done = EventStore(instance).retract(targets, reason, new, dry_run=dry_run)
    if dry_run:
        return {"dry_run": True, "count": len(done), "would_retract": done}
    if events_file is None:
        return done[0]
    return {"count": len(done), "retracted": done}
