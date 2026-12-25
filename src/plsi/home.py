"""PLSI_HOME as a whole (every instance, team.json, role, interview, research, journal, feedback): `plsi home move`
copies it to a new folder and removes the old one only once every file's hash matches; `plsi backup` writes it to one
private zip, its files under `home/` and manifest.json (version, time, each file's size and sha256); `plsi restore`
checks every hash before the home is replaced. Symlinks are never followed or archived."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import zipfile
from collections.abc import Iterator
from pathlib import Path
from typing import IO, Any

from plsi import __version__, files, paths
from plsi.clock import now, ts_filename
from plsi.errors import EnvironmentProblem, NotFound, UsageError, ValidationError

KIND = "plsi_backup"
MANIFEST = "manifest.json"
PREFIX = "home/"  # the archive folder that holds PLSI_HOME's files
CHUNK = 1 << 20  # bytes read at a time


def _walk(root: Path) -> Iterator[tuple[str, Path]]:
    """(posix path relative to root, path) for every regular file under root; symlinks are skipped."""
    for folder, dirs, names in os.walk(root):  # never follows a symlinked folder
        dirs.sort()
        for name in sorted(names):
            path = Path(folder, name)
            if path.is_file() and not path.is_symlink():
                yield path.relative_to(root).as_posix(), path


def _copy(src: IO[bytes], dst: IO[bytes], limit: int | None = None) -> tuple[str, int]:
    """Copy one stream to another -> (sha256, bytes); more than `limit` bytes raises BACKUP_DAMAGED."""
    digest, size = hashlib.sha256(), 0
    while chunk := src.read(CHUNK):
        size += len(chunk)
        if limit is not None and size > limit:
            raise ValidationError("a file in the backup is larger than its manifest says", code="BACKUP_DAMAGED")
        digest.update(chunk)
        dst.write(chunk)
    return digest.hexdigest(), size


def _hashes(root: Path) -> dict[str, str]:
    return {rel: files.sha256_file(path) for rel, path in _walk(root)}


def _empty(folder: Path) -> bool:
    return not folder.exists() or (folder.is_dir() and not any(folder.iterdir()))


def _within(folder: Path, root: Path) -> bool:
    return folder == root or root in folder.parents


def _outside_checkout(folder: Path) -> None:
    """Health data never goes inside the code checkout, where git could pick it up."""
    if _within(folder, paths.REPO_ROOT):
        raise UsageError(f"{folder} is inside the code checkout {paths.REPO_ROOT}", code="IN_CHECKOUT",
                         hint="a folder outside the checkout, e.g. ~/PLSI-backups")


def _plsi_home(home: Path) -> None:
    """The folder holds PLSI data (team.json, a PLSI_HOME folder or an instance), not just any files."""
    if not paths.holds_data(home):
        raise NotFound(f"PLSI_HOME {home} holds no data", code="HOME_EMPTY")
    if not ((home / "team.json").is_file() or any((home / d).is_dir() for d in paths.HOME_DIRS)
            or any(p.is_dir() and (p / "subject.json").is_file() for p in home.iterdir())):
        raise ValidationError(f"{home} holds no PLSI data (no team.json, instance or PLSI folder); nothing was done",
                              code="NOT_A_PLSI_HOME", hint="check PLSI_HOME")


def move(to: str) -> dict[str, Any]:
    """`home move --to DIR`: an empty DIR on the same disk is a rename; otherwise copy PLSI_HOME, check every file's
    hash, then remove the old folder."""
    src, dst = paths.plsi_home().resolve(), Path(to).expanduser().resolve()
    _plsi_home(src)
    if _within(src, dst) or _within(dst, src):
        raise UsageError(f"{dst} is PLSI_HOME or inside it (or holds it)", code="MOVE_NESTED")
    _outside_checkout(dst)
    if not _empty(dst):
        raise UsageError(f"{dst} is not empty; nothing was moved", code="TARGET_NOT_EMPTY",
                         hint="choose a new or empty folder")
    before = _hashes(src)
    dst.parent.mkdir(parents=True, exist_ok=True)
    if src.stat().st_dev == dst.parent.stat().st_dev:
        if dst.exists():
            dst.rmdir()
        src.rename(dst)
        return _moved(src, dst, len(before))
    shutil.copytree(src, dst, symlinks=True, dirs_exist_ok=True)
    if _hashes(dst) != before:
        raise EnvironmentProblem(f"the copy in {dst} does not match {src}; the old folder is kept", code="MOVE_UNVERIFIED",
                                 hint=f"a file changed while copying: stop the running bots, empty {dst} and move again")
    shutil.rmtree(src)
    return _moved(src, dst, len(before))


def _moved(src: Path, dst: Path, count: int) -> dict[str, Any]:
    out: dict[str, Any] = {"from": str(src), "to": str(dst), "files": count}
    if dst != paths.default_home().resolve():
        out["hint"] = f"set PLSI_HOME={dst} in the environment every bot runs plsi with"
    return out


def backup(to: str) -> dict[str, Any]:
    """`backup --to DIR`: PLSI_HOME into DIR/plsi-backup_<time>.zip, owner-only, with its manifest."""
    home, folder = paths.plsi_home().resolve(), Path(to).expanduser().resolve()
    _plsi_home(home)
    if _within(folder, home):
        raise UsageError(f"{folder} is PLSI_HOME or inside it: a backup there is lost with it", code="BACKUP_NESTED",
                         hint="a folder outside PLSI_HOME and the code checkout")
    _outside_checkout(folder)
    folder.mkdir(parents=True, exist_ok=True)
    archive = folder / f"plsi-backup_{ts_filename()}.zip"
    part = archive.with_name(f".{archive.name}.part")
    entries: dict[str, dict[str, Any]] = {}
    try:
        with files.create_new(part, private=True) as fh, zipfile.ZipFile(fh, "w", zipfile.ZIP_DEFLATED) as z:
            for rel, path in _walk(home):
                with path.open("rb") as src, z.open(PREFIX + rel, "w", force_zip64=True) as dst:
                    sha, size = _copy(src, dst)
                entries[rel] = {"sha256": sha, "bytes": size}
            manifest = {"kind": KIND, "schema_version": 1, "plsi_version": __version__,
                        "created_at": now().isoformat(timespec="seconds"), "home": str(home), "files": entries}
            z.writestr(MANIFEST, json.dumps(manifest, indent=2, sort_keys=True))
        os.replace(part, archive)
    finally:
        part.unlink(missing_ok=True)
    return {"file": str(archive), "files": len(entries), "bytes": sum(e["bytes"] for e in entries.values())}


def _manifest(z: zipfile.ZipFile) -> dict[str, Any]:
    try:
        doc = json.loads(z.read(MANIFEST))
    except (KeyError, ValueError):
        doc = None
    if not isinstance(doc, dict) or doc.get("kind") != KIND or not isinstance(doc.get("files"), dict):
        raise ValidationError("not a PLSI backup (no valid manifest.json)", code="NOT_A_BACKUP")
    if set(z.namelist()) != {MANIFEST} | {PREFIX + rel for rel in doc["files"]}:
        raise ValidationError("the archive's files differ from its manifest", code="BACKUP_DAMAGED")
    return doc


def _extract(z: zipfile.ZipFile, entries: dict[str, dict[str, Any]], into: Path) -> None:
    """Every manifest file into `into` (safe paths only), checking its size and sha256."""
    for rel, meta in entries.items():
        target = paths.safe_join(into, *rel.split("/"))
        target.parent.mkdir(parents=True, exist_ok=True)
        with z.open(PREFIX + rel) as src, files.create_new(target, private=True) as dst:
            sha, size = _copy(src, dst, meta.get("bytes"))
        if (sha, size) != (meta.get("sha256"), meta.get("bytes")):
            raise ValidationError(f"{rel} in the backup does not match its manifest", code="BACKUP_DAMAGED")


def restore(source: str, replace: bool = False) -> dict[str, Any]:
    """`restore --from FILE [--replace]`: check and unpack a backup beside PLSI_HOME, then make it the home. A home
    that holds data is refused, or with --replace kept as <home>.before-restore-<time>."""
    home = paths.plsi_home().resolve()
    if paths.holds_data(home) and not replace:
        raise UsageError(f"PLSI_HOME {home} already holds data; nothing was restored", code="HOME_NOT_EMPTY",
                         hint="--replace keeps the current home beside it and restores")
    try:
        archive = zipfile.ZipFile(Path(source).expanduser())
    except FileNotFoundError:
        raise NotFound(f"no backup at {source}", code="BACKUP_NOT_FOUND") from None
    except zipfile.BadZipFile:
        raise ValidationError(f"{source} is not a zip archive", code="NOT_A_BACKUP") from None
    with archive as z:
        manifest = _manifest(z)
        staging = home.with_name(f".{home.name}.restoring-{ts_filename()}")
        staging.mkdir(parents=True, mode=0o700)
        try:
            _extract(z, manifest["files"], staging)
        except BaseException:
            shutil.rmtree(staging)
            raise
    kept = None
    if home.exists() and not _empty(home):
        kept = home.with_name(f"{home.name}.before-restore-{ts_filename()}")
        home.rename(kept)
    elif home.exists():
        home.rmdir()
    staging.rename(home)
    return {"home": str(home), "files": len(manifest["files"]), "from_version": manifest.get("plsi_version"),
            "created_at": manifest.get("created_at"), "kept": str(kept) if kept else None}
