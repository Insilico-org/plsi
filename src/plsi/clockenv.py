"""The methylation clocks in a side Python environment, for a main Python the clocks packages do not build on (3.13:
ecos has no build). `plsi clocks install` makes it with uv and installs only the clocks packages there;
plsi.map.biolearn sends each call to it as one subprocess (`python -m plsi.clockenv`, plsi's own source on its
path, JSON in and out)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import plsi
from plsi import errors
from plsi.tuning import CLOCKS_RUN_TIMEOUT_S

PYTHON = "3.12"  # the side environment's Python
PACKAGE = Path(plsi.__file__).resolve().parent  # the plsi package the side Python imports
UV_HINT = ("install uv (https://docs.astral.sh/uv/getting-started/installation/), then plsi clocks install; or run "
           f"PLSI from a Python 3.11 or {PYTHON} environment")


def folder() -> Path:
    return Path.home() / ".plsi-clocks-venv"


def python() -> Path:
    return folder() / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def source() -> Path:
    """The folder put on the side Python's path: the source folder holding plsi, or for an installed wheel a folder in
    the side environment linking plsi alone, so the side Python never loads the main environment's packages."""
    if PACKAGE.parent.name != "site-packages":
        return PACKAGE.parent
    linked = folder() / "plsi-source"
    if not (linked / "plsi").exists():
        linked.mkdir(parents=True, exist_ok=True)
        (linked / "plsi").symlink_to(PACKAGE, target_is_directory=True)
    return linked


def ready() -> bool:
    """The side environment exists and this process is not running in it."""
    return python().is_file() and Path(sys.prefix).resolve() != folder().resolve()


def can_build() -> bool:
    return shutil.which("uv") is not None


def _last(proc: subprocess.CompletedProcess[str]) -> str:
    return ((proc.stderr or proc.stdout).strip().splitlines() or ["no output"])[-1][:200]


def _uv(args: list[str], timeout: int) -> subprocess.CompletedProcess[str]:
    uv = shutil.which("uv")
    if not uv:
        raise errors.DependencyMissing(f"methylation clocks need a Python {PYTHON} side environment here and uv to "
                                       "make it; uv is not installed", code="CLOCKS_NEED_UV", hint=UV_HINT)
    try:
        return subprocess.run([uv, *args], check=False, capture_output=True, text=True, encoding="utf-8", errors="replace",
                              timeout=timeout)
    except subprocess.TimeoutExpired:
        raise errors.DependencyMissing("methylation clocks not installed: uv took too long; PLSI works without them",
                                       hint="retry plsi clocks install later") from None


def build(reqs: list[str], timeout: int) -> dict[str, Any]:
    """Make the side environment with uv (which fetches Python PYTHON when missing; an existing one is kept and
    brought to `reqs`, as after an update), install `reqs` there and check that biolearn answers from it. A failure removes an environment this call made."""
    made = None if python().is_file() else _uv(["venv", "--python", PYTHON, str(folder())], timeout)
    if made is not None and made.returncode != 0:
        raise errors.DependencyMissing(f"uv could not make a Python {PYTHON} environment: {_last(made)}",
                                       code="CLOCKS_SIDE_ENV", hint=f"uv python install {PYTHON}, then plsi clocks install")
    pip = _uv(["pip", "install", "--python", str(python()), *reqs], timeout)
    try:
        if pip.returncode != 0:
            raise errors.DependencyMissing(_last(pip))
        found = call({"op": "check"})
    except errors.DependencyMissing as exc:
        if made is not None:
            shutil.rmtree(folder(), ignore_errors=True)
        raise errors.DependencyMissing(f"methylation clocks not installed in the Python {PYTHON} environment: "
                                       f"{exc.message}; PLSI works without them", code="CLOCKS_SIDE_ENV",
                                       hint="retry plsi clocks install later") from None
    return {"installed": reqs, "side_env": str(folder()), "python": PYTHON, "biolearn": found["biolearn"]}


def call(request: dict[str, Any]) -> Any:
    """One request to the side Python -> its JSON answer; DependencyMissing when it cannot answer."""
    try:
        proc = subprocess.run([str(python()), "-m", "plsi.clockenv"], input=json.dumps(request), check=False,
                              capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=CLOCKS_RUN_TIMEOUT_S,
                              env=os.environ | {"PYTHONPATH": str(source())})
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise errors.DependencyMissing(f"the clocks environment did not answer: {exc}", hint=errors.CLOCKS_EXTRA) from None
    if proc.returncode != 0:
        raise errors.DependencyMissing(f"the clocks environment failed: {_last(proc)}", hint=errors.CLOCKS_EXTRA)
    try:
        return json.loads(proc.stdout)
    except ValueError:
        raise errors.DependencyMissing(f"the clocks environment answered no JSON: {_last(proc)}",
                                       hint=errors.CLOCKS_EXTRA) from None


def _answer(request: dict[str, Any]) -> Any:
    """The side Python's half: one request against plsi.map.biolearn, which imports biolearn here."""
    from importlib.metadata import version

    from plsi.map import biolearn

    if request["op"] == "run":
        return biolearn.run_file(request["names"], Path(request["betas"]), age=request["age"], sex=request["sex"])
    clocks = biolearn.clocks()
    return {"biolearn": version("biolearn")} if request["op"] == "check" else clocks


if __name__ == "__main__":
    sys.stdout.write(json.dumps(_answer(json.load(sys.stdin))))
