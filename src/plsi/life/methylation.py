"""`plsi ingest --methylation`: a DNA-methylation beta matrix CSV -> one artifact observation, its betas kept as an
instance artifact for the clocks. Needs pandas (the clocks extra)."""

from __future__ import annotations

import gzip
import io
from datetime import datetime
from pathlib import Path

from plsi.clock import now
from plsi.errors import CLOCKS_EXTRA, DependencyMissing, ValidationError
from plsi.files import atomic_write_bytes, sha256_hex
from plsi.life.importers import Imported
from plsi.vocab import CodeSystem, ObservationKind, OriginKind, TimeBasis

CHUNK_ROWS = 200_000  # CpG rows read at a time


def from_methylation(path: Path, instance_dir: Path, sample: str | None, file_sha256: str, effective_at: datetime | None) -> Imported:
    """Methylation beta matrix CSV (first column CpG id, then one column per sample). Requires pandas (clocks extra).

    Streams the file; several sample columns require `sample`. Drops rs* and ch.* probes; sample names are not stored.
    Writes artifacts/methylation/<sha256>.csv.gz (columns: cpg,beta) and returns ONE artifact observation whose
    value_text is the artifact sha256. Without effective_at the time is now() with basis assumed (never scores).
    """
    try:
        import pandas as pd
    except ImportError:
        raise DependencyMissing("methylation import needs pandas from the clocks extra", hint=CLOCKS_EXTRA) from None
    columns = list(pd.read_csv(path, nrows=0).columns)
    samples = columns[1:]
    if not samples:
        raise ValidationError("methylation file needs a CpG id column and at least one sample column", code="METHYLATION_FORMAT")
    if sample is None and len(samples) > 1:
        raise ValidationError(f"the file has {len(samples)} sample columns", code="SAMPLE_REQUIRED", hint="pass --sample COL")
    column = sample if sample is not None else samples[0]
    if column not in samples:
        raise ValidationError("--sample does not name a sample column", code="SAMPLE_NOT_FOUND")
    buf, kept, dropped = io.StringIO(), 0, 0
    buf.write("cpg,beta\n")
    try:
        for chunk in pd.read_csv(path, usecols=[columns[0], column], index_col=0, dtype={column: "float64"}, chunksize=CHUNK_ROWS):
            betas = chunk[column].dropna()
            probe = betas.index.astype(str)
            keep = ~(probe.str.startswith("rs") | probe.str.startswith("ch."))
            dropped += int((~keep).sum())
            betas = betas[keep]
            if ((betas < 0) | (betas > 1)).any():
                raise ValidationError("beta values must lie in [0, 1] (M-values are not supported)", code="METHYLATION_FORMAT")
            betas.to_csv(buf, header=False, lineterminator="\n")
            kept += len(betas)
    except ValueError as exc:
        raise ValidationError(f"unreadable methylation matrix: {exc}", code="METHYLATION_FORMAT") from None
    if not kept:
        raise ValidationError("no CpG beta values left after dropping rs*/ch.* probes", code="METHYLATION_FORMAT")
    data = gzip.compress(buf.getvalue().encode("utf-8"), mtime=0)
    artifact = sha256_hex(data)
    atomic_write_bytes(instance_dir / "artifacts" / "methylation" / f"{artifact}.csv.gz", data)
    out = Imported(warnings=[f"DROPPED_PROBES: {dropped}"] if dropped else [])
    out.add(0, {
        "kind": ObservationKind.ARTIFACT.value, "code": {"system": CodeSystem.CPG.value, "code": "methylation_betas"},
        "original_text": "DNA methylation beta values", "value_text": artifact,
        "effective_at": effective_at or now(),
        "effective_basis": (TimeBasis.USER_STATED if effective_at else TimeBasis.ASSUMED).value,
        "origin": {"kind": OriginKind.METHYLATION.value, "file_sha256": file_sha256},
    })
    return out
