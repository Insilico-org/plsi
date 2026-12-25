"""`plsi box`: this computer's free disk and memory, the caches that rebuild themselves, the largest folders and
processes; `box clean` empties only those caches; `box guard` refuses a job that would not fit. Memory and processes
come from Linux /proc and are null where it is missing. Reads only, except `box clean --yes`."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

from plsi import errors, files, paths

LOCAL_HINT = ("wait for the running heavy job to end, end leftover processes (plsi box show), free caches "
              "(plsi box clean), or hand the job to a larger machine")
HOST_HINT = "wait for the host's running job, ask the user for a larger share of it, or split the step"
DISK_LOW_GB = 10.0  # free disk below this on a volume PLSI writes to is reported as low
RAM_LOW_GB = 2.0  # available memory below this is reported as low
TOP = 10  # folders and processes listed
STATUS_KEYS = ("keys machine, path, ram_available_gb and disk_free_gb (the probe's readings), project_used_gb (du -s), "
               "grant_ram_gb and grant_disk_gb (the share the user granted)")
LABEL_CHARS = 60  # a host's own name for itself or its folder, as far as a message repeats it
CLEAN_TIMEOUT_S = 600
CACHE_DIRS = (("pip", ".cache/pip"), ("uv", ".cache/uv"), ("npm", ".npm/_cacache"))
CONDA_ROOTS = ("micromamba", "mamba-root", "miniforge3", "mambaforge", "miniconda3", "anaconda3", ".conda")
SCRIPT_SUFFIXES = (".py", ".r", ".R", ".sh", ".jl", ".ipynb")
WORKSPACE = Path("/workspace")
PROC = Path("/proc")
_GIB = 1024 ** 3


def _gb(size: int) -> float:
    return round(size / _GIB, 2)


def _bytes(st: os.stat_result) -> int:
    return getattr(st, "st_blocks", 0) * 512 or st.st_size


def _size(path: Path) -> int:
    """Bytes on disk under `path`, symlinks not followed, a hard-linked file counted once; unreadable parts skipped."""
    if not path.is_dir() or path.is_symlink():
        return _bytes(path.lstat())
    total, seen, stack = 0, set(), [path]
    while stack:
        try:
            entries = list(os.scandir(stack.pop()))
        except OSError:
            continue
        for entry in entries:
            try:
                st = entry.stat(follow_symlinks=False)
            except OSError:
                continue
            if entry.is_dir(follow_symlinks=False):
                stack.append(Path(entry.path))
            elif st.st_nlink < 2 or (st.st_dev, st.st_ino) not in seen:
                seen.add((st.st_dev, st.st_ino))
                total += _bytes(st)
    return total


def _roots() -> list[Path]:
    roots = (p.resolve() for p in (paths.plsi_home(), WORKSPACE, Path.home()) if p.is_dir())
    return list(dict.fromkeys(roots))


def _disk() -> list[dict[str, Any]]:
    volumes: dict[int, dict[str, Any]] = {}
    for root in _roots():
        usage = shutil.disk_usage(root)
        volumes.setdefault(root.stat().st_dev, {"path": str(root), "total_gb": _gb(usage.total),
                                                "free_gb": _gb(usage.free)})
    return list(volumes.values())


def _memory() -> dict[str, float | None] | None:
    meminfo = PROC / "meminfo"
    if not meminfo.is_file():
        return None
    kb = {}
    for line in meminfo.read_text(encoding="utf-8").splitlines():
        name, _, value = line.partition(":")
        if value.strip().endswith("kB"):
            kb[name] = int(value.split()[0]) * 1024
    available = kb.get("MemAvailable")
    return {"total_gb": _gb(kb.get("MemTotal", 0)), "available_gb": None if available is None else _gb(available),
            "swap_gb": _gb(kb.get("SwapTotal", 0))}


def _script(cmdline: bytes) -> str | None:
    """The script a process runs, by file name only: arguments can carry keys and are never shown, so only a bare
    path to a script file counts (no space, `=` or leading `-`)."""
    args = (a.decode("utf-8", "replace") for a in cmdline.split(b"\0")[1:])
    return next((Path(a).name for a in args if a.endswith(SCRIPT_SUFFIXES) and not a.startswith("-")
                 and not any(c.isspace() or c == "=" for c in a)), None)


def _processes(top: int) -> list[dict[str, Any]]:
    rows = []
    for status in PROC.glob("[0-9]*/status"):
        try:
            text = status.read_text(encoding="utf-8", errors="replace")
            fields = dict(line.split(":", 1) for line in text.splitlines() if ":" in line)
            script = _script((status.parent / "cmdline").read_bytes())
        except OSError:
            continue
        if "VmRSS" in fields:
            rows.append({"pid": int(status.parent.name), "name": fields.get("Name", "").strip(), "script": script,
                         "rss_gb": _gb(int(fields["VmRSS"].split()[0]) * 1024)})
    return sorted(rows, key=lambda r: -r["rss_gb"])[:top]


def _conda_pkgs() -> list[Path]:
    named = [Path(p) for p in os.environ.get("CONDA_PKGS_DIRS", "").split(",") if p]
    if prefix := os.environ.get("MAMBA_ROOT_PREFIX"):
        named.append(Path(prefix) / "pkgs")
    named += [Path.home() / root / "pkgs" for root in CONDA_ROOTS]
    return [p for p in dict.fromkeys(named) if p.is_dir()]


def _caches() -> list[dict[str, Any]]:
    found = [(name, Path.home() / rel) for name, rel in CACHE_DIRS if (Path.home() / rel).is_dir()]
    found += [("conda", p) for p in _conda_pkgs()]
    return [{"cache": name, "path": str(p), "gb": _gb(_size(p))} for name, p in found]


def _sizes(root: Path) -> list[tuple[int, Path]]:
    """Each entry of `root` with its bytes, largest first; sorted and summed in bytes, rounded only for display."""
    try:
        entries = list(root.iterdir())
    except OSError:
        return []
    return sorted(((_size(p), p) for p in entries), key=lambda r: -r[0])


def _parts(sizes: list[tuple[int, Path]]) -> list[dict[str, Any]]:
    return [{"path": str(p), "gb": _gb(n)} for n, p in sizes]


def _folder(path: str) -> dict[str, Any]:
    root = Path(path)
    if not root.is_dir():
        raise errors.NotFound(f"no folder at {path}", hint="pass the analysis or project folder")
    sizes = _sizes(root)
    return {"path": str(root.resolve()), "gb": _gb(sum(n for n, _ in sizes)), "parts": _parts(sizes)}


def show(path: str | None = None, top: int | None = None) -> dict[str, Any]:
    if path:
        return _folder(path)
    top, roots = top or TOP, _roots()
    largest = sorted(((n, p) for root in roots for n, p in _sizes(root) if p.resolve() not in roots),
                     key=lambda r: -r[0])
    disk, memory = _disk(), _memory()
    low = [f"{v['path']}: {v['free_gb']} GB free" for v in disk if v["free_gb"] < DISK_LOW_GB]
    if memory and memory["available_gb"] is not None and memory["available_gb"] < RAM_LOW_GB:
        low.append(f"memory: {memory['available_gb']} GB available")
    return {"disk": disk, "memory": memory, "caches": _caches(),
            "largest": _parts(largest[:top]), "processes": _processes(top), "low": low}


def _conda_cleans(stores: list[Path]) -> list[list[str]]:
    """micromamba once per listed store's root, else the first of mamba or conda; nothing when no store was listed."""
    if not stores:
        return []
    if exe := shutil.which("micromamba"):
        return [[exe, "clean", "--all", "--yes", "--root-prefix", str(p.parent)] for p in stores]
    exe = shutil.which("mamba") or shutil.which("conda")
    return [[exe, "clean", "--all", "--yes"]] if exe else []


def _run(cmd: list[str]) -> str | None:
    """None when the clean worked, else why not."""
    try:
        done = subprocess.run(cmd, capture_output=True, timeout=CLEAN_TIMEOUT_S, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return type(exc).__name__
    return None if done.returncode == 0 else f"exit {done.returncode}"


def clean(yes: bool = False) -> dict[str, Any]:
    """Empty the caches `show` lists. Without --yes nothing is removed: `free_gb` is what would be freed."""
    before = _caches()
    total = round(sum(c["gb"] for c in before), 2)
    if not yes:
        return {"removed": False, "free_gb": total, "caches": before, "failed": []}
    failed = []
    for cache in (c for c in before if c["cache"] != "conda"):
        try:
            shutil.rmtree(cache["path"])
        except OSError as exc:
            failed.append({"cache": cache["path"], "why": type(exc).__name__})
    for cmd in _conda_cleans([Path(c["path"]) for c in before if c["cache"] == "conda"]):
        if why := _run(cmd):
            failed.append({"cache": " ".join([Path(cmd[0]).name, *cmd[1:]]), "why": why})
    if failed:
        errors.warn("CLEAN_INCOMPLETE", f"{len(failed)} cache(s) could not be emptied: see failed")
    freed = round(total - sum(c["gb"] for c in _caches()), 2)
    return {"removed": True, "free_gb": freed, "caches": before, "failed": failed}


def _here(path: str | None) -> dict[str, Any]:
    """What this computer has where the job would write."""
    start = Path(path) if path else paths.plsi_home()
    where = next(p for p in (start, *start.parents) if p.exists())
    memory = _memory()
    return {"machine": "this computer", "path": str(where), "disk_free_gb": _gb(shutil.disk_usage(where).free),
            "ram_available_gb": memory["available_gb"] if memory else None}


def _label(value: Any, fallback: str) -> str:
    """One line of a host's own words, kept short: it is written from a probe's output and ends up in a message."""
    text = " ".join(str(value).split())[:LABEL_CHARS] if value else ""
    return text or fallback


def _number(doc: dict[str, Any], key: str) -> float | None:
    value = doc.get(key)
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def _reported(status: str) -> dict[str, Any]:
    """Another machine's readings as `bioinfo/remote` copies them from a probe (what the machine has free, what the
    project already holds there) and the share the user granted; the job's share is computed here: memory, the smaller
    of the grant and what is free; disk, the smaller of the grant less what the project holds and what is free. A
    reading or grant the file lacks is None and refuses a job that needs it."""
    doc = files.load_json(status)
    if not isinstance(doc, dict):
        raise errors.ValidationError(f"{Path(status).name} is not a JSON object", code="BAD_TABLE", hint=STATUS_KEYS)
    ram, free = _number(doc, "ram_available_gb"), _number(doc, "disk_free_gb")
    grant_ram, grant_disk, used = _number(doc, "grant_ram_gb"), _number(doc, "grant_disk_gb"), _number(doc, "project_used_gb")
    share_ram = min(ram, grant_ram) if ram is not None and grant_ram is not None else None
    share_disk = (min(free, max(grant_disk - used, 0.0)) if None not in (free, grant_disk, used) else None)
    return {"machine": _label(doc.get("machine"), "the host"), "path": _label(doc.get("path"), "the job's folder"),
            "ram_available_gb": round(share_ram, 2) if share_ram is not None else None,
            "disk_free_gb": round(share_disk, 2) if share_disk is not None else None}


def guard(ram: float | None = None, disk: float | None = None, path: str | None = None,
          status: str | None = None) -> dict[str, Any]:
    """Refuse a job that does not fit where it would run: this computer (at `path`, else PLSI_HOME), or the machine
    whose readings `status` holds. Unreadable memory on this computer warns, because /proc is missing on some
    systems; a reading missing from a status file refuses, because an unread check is not a pass."""
    seen = _reported(status) if status else _here(path)
    available, free = seen["ram_available_gb"], seen["disk_free_gb"]
    short = []
    if ram is not None and available is not None and available < ram:
        short.append(f"{available} GB of memory available, the job needs {ram}")
    if disk is not None and free is not None and free < disk:
        short.append(f"{free} GB free at {seen['path']}, the job needs {disk}")
    if status:
        short += [f"no reading or grant of {name} in {Path(status).name}"
                  for name, need, got in (("memory", ram, available), ("disk", disk, free))
                  if need is not None and got is None]
    if short:
        raise errors.EnvironmentProblem(f"{seen['machine']} cannot take the job now: " + "; ".join(short),
                                        code="NO_ROOM", hint=HOST_HINT if status else LOCAL_HINT)
    if not status and ram is not None and available is None:
        errors.warn("MEMORY_UNKNOWN", "available memory cannot be read on this computer")
    return {"ok": True, "machine": seen["machine"], "ram_available_gb": available, "disk_free_gb": free,
            "path": seen["path"]}
