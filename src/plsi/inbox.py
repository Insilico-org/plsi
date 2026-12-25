"""`plsi inbox save|list`: the one folder for the files the user or another bot sends, <PLSI_HOME>/inbox/ (one
person's or patient's files in inbox/<label>/). A file is kept unchanged and unopened until its owner reads it."""

from __future__ import annotations

import os
import re
import secrets
import shutil
from pathlib import Path
from typing import Any

from plsi.errors import NotFound, UsageError
from plsi.files import create_new, read_input_bytes, sha256_file, unique_stem
from plsi.life.importers import SNIFF_BYTES, UNSUPPORTED_HINT, unsupported_format
from plsi.paths import plsi_home, safe_join, validate_id

INBOX = "inbox"  # one of paths.HOME_DIRS, so never an instance name
_UNSAFE_RE = re.compile(r"[^\w.\- ]+")


def _folder(label: str | None) -> Path:
    base = plsi_home() / INBOX
    return base if label is None else safe_join(base, validate_id(label, "inbox label"))


def _entry(path: Path) -> dict[str, Any]:
    """{path, name, bytes, unsupported?} of one kept file; `unsupported` names a format PLSI keeps but cannot read."""
    with open(path, "rb") as fh:
        kind = unsupported_format(fh.read(SNIFF_BYTES), path.name)
    out: dict[str, Any] = {"path": str(path), "name": path.name, "bytes": path.stat().st_size}
    if kind:
        out["unsupported"] = {"code": "UNSUPPORTED_FORMAT", "format": kind, "hint": UNSUPPORTED_HINT}
    return out


def _files(folder: Path) -> list[Path]:
    return sorted(p for p in folder.iterdir() if p.is_file() and not p.name.startswith(".")) if folder.is_dir() else []


def save(file: str, name: str | None = None, label: str | None = None) -> dict[str, Any]:
    """Copy `file` ('-' = stdin, then `name` is required) unchanged into the inbox (`label`: its subfolder).
    The same content already there is not copied again (`duplicate`); another file of the same name gets -2, -3.
    Returns {path, name, bytes, sha256, duplicate, unsupported?}."""
    if file == "-" and not name:
        raise UsageError("--name goes with --file - (stdin)")
    if file != "-" and not Path(file).is_file():
        raise NotFound(f"input file not found: {Path(file).name}", code="FILE_NOT_FOUND")
    raw = Path(name or file).name
    clean = _UNSAFE_RE.sub("_", raw).lstrip(".") or "file"
    folder = _folder(label)
    folder.mkdir(parents=True, exist_ok=True)
    data = read_input_bytes(file) if file == "-" else None
    size = len(data) if data is not None else Path(file).stat().st_size
    tmp = folder / f".{secrets.token_hex(6)}.tmp"
    try:
        with create_new(tmp, private=True) as dst:
            if data is not None:
                dst.write(data)
            else:
                with Path(file).open("rb") as src:
                    shutil.copyfileobj(src, dst)
        sha = sha256_file(tmp)
        kept = next((p for p in _files(folder) if p.stat().st_size == size and sha256_file(p) == sha), None)
        duplicate = kept is not None
        if kept is None:
            stem, suffix = Path(clean).stem, Path(clean).suffix
            kept = unique_stem(folder, stem, suffix)
            kept = kept.with_name(kept.name + suffix)
            os.replace(tmp, kept)
        return {**_entry(kept), "sha256": sha, "duplicate": duplicate}
    finally:
        tmp.unlink(missing_ok=True)


def list_files(label: str | None = None) -> dict[str, Any]:
    """`plsi inbox list`: the files kept in the inbox (or its `label` subfolder) by name, and its
    subfolders (labels, `done`)."""
    folder = _folder(label)
    subfolders = sorted(p.name for p in folder.iterdir() if p.is_dir()) if folder.is_dir() else []
    return {"folder": str(folder), "files": [_entry(p) for p in _files(folder)], "folders": subfolders}
