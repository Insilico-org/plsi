"""`plsi figure verify`: the data a figure panel draws, checked against the results file it was drawn from, so a
picture can never carry a number its source does not hold. The figure script writes one plotted table per panel
(the rows and values it drew, and any number it printed as text in a `label` column); this module reads both tables
and refuses on any plotted key missing from the source, any value that differs from the source, and any number in a
label that is not a source value of that row at the precision shown. Reads files only.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from pathlib import Path
from typing import Any

from plsi.bio.tables import rows
from plsi.errors import GateFailed, violation
from plsi.files import sha256_file
from plsi.vocab import FigureRule

REL_TOL = 1e-6  # plotted values are copies of the source, not recomputations
LABEL = "label"  # the plotted table's column of text drawn on the figure
_NUMBER = re.compile(r"(?<![\d.])[-−]?\d[\d,]*(?:\.\d+)?(?:[eE][-+]?\d+)?")  # "1.17-1.77" is two positives
# not data: a confidence level ("95% CI") or a threshold ("p < 0.001")
_CONSTANT = re.compile(r"\b\d{2}(?:\.\d+)?\s?% ?(?:CI|confidence|interval)"
                       r"|[<>≤≥]=?\s*[-−]?\d[\d,]*(?:\.\d+)?(?:[eE][-+]?\d+)?", re.I)
_MAX_SHOWN = 20  # violations listed per rule; the counts hold the rest


def _number(value: str) -> float | None:
    try:
        x = float(str(value).replace(",", "").replace("−", "-"))
    except ValueError:
        return None
    return None if math.isnan(x) else x


def _same(a: str, b: str, tol: float) -> bool:
    x, y = _number(a), _number(b)
    if x is None or y is None:
        return str(a).strip() == str(b).strip()
    return math.isclose(x, y, rel_tol=tol, abs_tol=tol)


def _shown(token: str, values: list[float]) -> bool:
    """A number printed on the figure equals one of the row's source values at the precision it shows."""
    text = token.replace(",", "").replace("−", "-")
    decimals = len(text.split(".")[1]) if "." in text and "e" not in text.lower() else 0
    shown = float(text)
    return any(math.isclose(round(v, decimals), shown, abs_tol=0.5 * 10 ** -decimals + 1e-12) for v in values)


def _pairs(columns: str | None) -> list[tuple[str, str]]:
    """`plotted=source` pairs; a bare name compares the column of that name in both tables."""
    pairs = [c.strip().split("=", 1) for c in (columns or "").split(",") if c.strip()]
    return [(p[0].strip(), p[-1].strip()) for p in pairs]


def _row_problems(row: dict[str, str], src: dict[str, str], pairs: list[tuple[str, str]], tol: float,
                  where: str) -> list[dict[str, str]]:
    """One plotted row against its source row: every compared value, then every number printed in its label."""
    bad = [violation(where, FigureRule.VALUE_DIFFERS, f"{p} = {row[p]}, source {s} = {src[s]}")
           for p, s in pairs if not _same(row[p], src[s], tol)]
    values = [x for x in (_number(v) for v in src.values()) if x is not None]
    bad += [violation(where, FigureRule.LABEL_NUMBER, f"'{token}' in the label is not a source value of this row")
            for token in _NUMBER.findall(_CONSTANT.sub(" ", row.get(LABEL, ""))) if not _shown(token, values)]
    return bad


def verify(source: str, plotted: str, key: str, columns: str | None = None, complete: bool = False,
           tol: float | None = None) -> dict[str, Any]:
    tol = REL_TOL if tol is None else tol
    keys = tuple(k.strip() for k in key.split(",") if k.strip())
    pairs = _pairs(columns)
    plot_rows = rows(plotted, keys + tuple(p for p, _ in pairs))
    src_rows = rows(source, keys + tuple(s for _, s in pairs))
    if not pairs and plot_rows and src_rows:
        pairs = [(c, c) for c in plot_rows[0] if c in src_rows[0] and c not in keys and c != LABEL]
    index: dict[tuple[str, ...], dict[str, str]] = {}
    repeated: set[tuple[str, ...]] = set()
    for row in src_rows:
        k = tuple(row[c] for c in keys)
        if k in index:
            repeated.add(k)
        index[k] = row
    bad: list[dict[str, str]] = []
    for n, row in enumerate(plot_rows, start=2):
        k = tuple(row[c] for c in keys)
        where = f"{Path(plotted).name} line {n} ({'/'.join(k)})"
        if k in repeated:
            bad.append(violation(where, FigureRule.KEY_UNIQUE, "the source has this key more than once; key on more "
                                                               "columns"))
        elif k not in index:
            bad.append(violation(where, FigureRule.NOT_IN_SOURCE, "this key is not in the source"))
        else:
            bad += _row_problems(row, index[k], pairs, tol, where)
    if complete:
        drawn = {tuple(r[c] for c in keys) for r in plot_rows}
        bad += [violation("/".join(k), FigureRule.NOT_PLOTTED, "a source row the panel should draw is missing")
                for k in index.keys() - drawn - repeated]
    if bad:
        counts = Counter(b["rule"] for b in bad)
        shown = [b for rule in counts for b in [x for x in bad if x["rule"] == rule][:_MAX_SHOWN]]
        tally = ", ".join(f"{rule}: {n}" for rule, n in counts.items())
        raise GateFailed(shown, f"the plotted data differ from the source ({tally})")
    return {"source": str(source), "source_sha256": sha256_file(Path(source)), "plotted": str(plotted),
            "rows_checked": len(plot_rows), "columns_checked": [f"{p}={s}" for p, s in pairs],
            "labels_checked": sum(1 for r in plot_rows if r.get(LABEL)), "complete": complete}
