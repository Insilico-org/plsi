"""`plsi update sections`: the migration sections between the installed version and a release, read from the
release's tag before it is checked out. Every `# PLSI vA -> vB` heading of every file counts, so a minor's file with
appended patch sections is read whole."""

from __future__ import annotations

import re
import subprocess
from typing import Any

from plsi import __version__
from plsi.errors import NotFound, ValidationError
from plsi.paths import REPO_ROOT

GIT_TIMEOUT_S = 30
MIGRATIONS = "migration"
HEADING = re.compile(r"^# PLSI v(\S+) -> v(\d+\.\d+\.\d+)\s*$", re.MULTILINE)
VERSION = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)$")


def version_tuple(text: str) -> tuple[int, int, int]:
    found = VERSION.match(text.strip())
    if not found:
        raise ValidationError(f"not a version: {text!r}", code="BAD_VERSION", hint="like 0.7.0 or v0.7.0")
    return int(found[1]), int(found[2]), int(found[3])


def version_text(version: tuple[int, int, int]) -> str:
    return "{}.{}.{}".format(*version)


def _git(*args: str) -> str:
    try:
        done = subprocess.run(["git", "-C", str(REPO_ROOT), *args], capture_output=True, text=True,
                              timeout=GIT_TIMEOUT_S, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise NotFound(f"git could not run: {type(exc).__name__}", code="GIT_UNAVAILABLE") from None
    if done.returncode != 0:
        raise NotFound(f"git {args[0]} failed: {done.stderr.strip()[:200]}", code="GIT_FAILED",
                       hint="git -C <repo> fetch --tags, then the tag from git tag --list")
    return done.stdout


def split(text: str, file: str) -> list[dict[str, Any]]:
    """Every section of one migration file: its heading's versions and its text up to the next heading."""
    marks = list(HEADING.finditer(text))
    return [{"file": file, "heading": m[0].strip(), "from": m[1], "to": m[2],
             "text": text[m.start():marks[i + 1].start() if i + 1 < len(marks) else len(text)].strip()}
            for i, m in enumerate(marks)]


def sections(to: str, since: str | None = None) -> dict[str, Any]:
    """The sections whose target version is after `since` (default: the installed version) and up to `to`, oldest
    first, as the tag `v<to>` holds them."""
    start, end = version_tuple(since or __version__), version_tuple(to)
    if end <= start:
        raise ValidationError(f"{to} is not after {since or __version__}", code="NOT_NEWER")
    tag = "v" + version_text(end)
    if not _git("tag", "--list", tag).strip():
        raise NotFound(f"no tag {tag} in this checkout", code="TAG_NOT_FOUND",
                       hint="git -C <repo> fetch --tags, then the tag from git tag --list")
    names = [n for n in _git("ls-tree", "--name-only", f"{tag}:{MIGRATIONS}").split() if n.endswith(".md")]
    found = [s for n in names for s in split(_git("show", f"{tag}:{MIGRATIONS}/{n}"), n)
             if start < version_tuple(s["to"]) <= end]
    found.sort(key=lambda s: version_tuple(s["to"]))
    return {"from": version_text(start), "to": tag[1:], "tag": tag, "sections": found}
