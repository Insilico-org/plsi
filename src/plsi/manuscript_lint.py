"""`plsi manuscript lint`: a manuscript draft (markdown) checked for what a journal reader should never see -
numbers stuck to words, internal codes, timestamps, non-DOI links, research-record wording, a parenthetical repeated
on every mention - and for its shape (abstract and main-text length, headings inside the Discussion, main figures
first cited in order and each placed in the text as an image).
Reads the file only. Every hit has a line, a rule (ManuscriptRule) and the matched text; judging a hit that should
stay is the Writer's job, so the result is data, never a refusal.
"""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path
from typing import Any

from plsi import errors
from plsi.vocab import ManuscriptRule

ABSTRACT_WORDS = 300  # a structured abstract's ceiling when the journal names none
MAIN_WORDS = 5000  # Introduction to Conclusion, when the journal names none
REPEAT_MIN = 5  # the same parenthetical this often is a qualifier repeated on every mention
MAIN_SECTIONS = ("introduction", "background", "methods", "materials and methods", "results", "discussion",
                 "conclusion", "conclusions")
SKIPPED_SECTIONS = ("references", "bibliography")  # entries keep their own dates and words

_GLUED = (re.compile(r"\b([a-z]{3,})(\d+)\b"), re.compile(r"\b(\d+(?:\.\d+)?)([a-z]{3,})\b"))
_GLUED_OK = {"log", "top", "chr", "covid", "phase", "pmc", "mmol", "nmol", "pmol", "kda", "mers", "mer", "fold"}
_CODES = (
    re.compile(r"\b[0-9a-f]{32,}\b"),  # hashes
    re.compile(r"\bt\d{3,}u\b"),  # request ids
    re.compile(r"\bD-\d{3}[a-z]?\b"),  # diary ids
    re.compile(r"\b(?:Amendment|Gate|Stage) \d+\b"),
    re.compile(r"\brow ?\d+\b"),
    re.compile(r"\bplsi [a-z][a-z-]*"),  # commands
    re.compile(r"(?:/workspace|<PLSI_HOME>|/Users/|~/)\S*"),  # paths
    re.compile(r"\b[\w.-]+\.(?:csv|tsv|json|jsonl|parquet|py|R|ipynb|gz|h5ad?|xlsx)\b"),  # file names
    re.compile(r"\b[a-z][a-z0-9]*(?:_[a-z0-9]+)+\b"),  # snake_case field names
)
_TIME = (
    re.compile(r"\b\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}"),
    re.compile(r"\b\d{1,2}:\d{2}\s?(?:UTC|GMT|am|pm|AM|PM)\b"),
    re.compile(r"\b(?:UTC|GMT)\b"),
    re.compile(r"\b(?:Africa|America|Asia|Atlantic|Australia|Europe|Pacific)/[A-Z][A-Za-z_]+"),
)
_LINK = re.compile(r"https?://[^\s)\]>]+")
_MD_LINK = re.compile(r"\[[^\]]+\]\(https?://[^)]+\)")  # a hyperlinked citation in the text
_DOI = re.compile(r"https?://(?:dx\.)?doi\.org/", re.I)
_RECORD = re.compile(r"\b(?:frozen|freeze|precomputed|hand-?off|write-?up|marked verified|nominees?|backups?|"
                     r"as a check|picked|picks?)\b", re.I)
_PAREN = re.compile(r"\(([^()]{3,80})\)")
_CITATION = re.compile(r"^(?:Fig|Figure|Table|Supplementary|e\.g\.|i\.e\.|n ?=|p ?[<=]|\d)|et al", re.I)
_HEADING = re.compile(r"^(#{1,6})\s+(.*)$")
# Fig 2, Fig. 2, Figure 2, Figs. 2-4, Figures 2 and 3; not S2, a Supplementary or an Extended Data figure
_FIG_CITE = re.compile(r"\b(?<!Supplementary )(?<!Extended Data )Fig(?:ures?|s?\.?)\s?(\d+(?:\s*(?:,|and|&|-|\u2013)\s*\d+)*)(?!\d)")
_FIG_LIST = re.compile(r"(\d+)(?:\s*(?:-|\u2013)\s*(\d+))?")
_IMAGE = re.compile(r"^!\[([^\]]*)\]\(([^)]+)\)")
_IMAGE_NUMBER = re.compile(r"fig(?:ure)?[\s_.-]*(\d+)", re.I)  # Figure1.png, "Figure 1"; never FigureS1
_LEGEND = re.compile(r"^\*\*(?:Supplementary )?Fig")


def _sections(lines: list[str]) -> list[str]:
    """The `##` section each line belongs to, lower case ("" before the first)."""
    out, current = [], ""
    for line in lines:
        m = _HEADING.match(line)
        if m and len(m.group(1)) <= 2:
            current = m.group(2).strip().lower().rstrip(".")
        out.append(current)
    return out


def _words(text: str) -> int:
    return len(re.findall(r"\S+", re.sub(r"[*_#>|`]", " ", text)))


def _hit(line: int, rule: ManuscriptRule, text: str, context: str) -> dict[str, Any]:
    return {"line": line, "rule": rule.value, "text": text, "context": context.strip()[:160]}


def _line_hits(n: int, line: str, allow: tuple[str, ...]) -> list[dict[str, Any]]:
    hits = [_hit(n, ManuscriptRule.LINK, m.group(0), line) for m in _MD_LINK.finditer(line)]
    for m in _LINK.finditer(_MD_LINK.sub(" ", line)):
        url = m.group(0)
        if not _DOI.match(url) and not any(host in url for host in allow):
            hits.append(_hit(n, ManuscriptRule.LINK, url, line))
    plain = _LINK.sub(" ", _MD_LINK.sub(" ", line))
    for pattern in _CODES:
        hits += [_hit(n, ManuscriptRule.INTERNAL_CODE, m.group(0), line) for m in pattern.finditer(plain)]
    for pattern in _TIME:
        hits += [_hit(n, ManuscriptRule.TIMESTAMP, m.group(0), line) for m in pattern.finditer(plain)]
    for pattern in _GLUED:
        for m in pattern.finditer(plain):
            word = next(g for g in m.groups() if g.isalpha())
            if word not in _GLUED_OK:
                hits.append(_hit(n, ManuscriptRule.GLUED_NUMBER, m.group(0), line))
    hits += [_hit(n, ManuscriptRule.RECORD_WORD, m.group(0), line) for m in _RECORD.finditer(plain)]
    return hits


def _structure(lines: list[str], sections: list[str], abstract_words: int, main_words: int) -> tuple[list, dict]:
    words: Counter[str] = Counter()
    hits = []
    for n, (line, section) in enumerate(zip(lines, sections), start=1):
        heading = _HEADING.match(line)
        if heading and len(heading.group(1)) > 2 and section == "discussion":
            hits.append(_hit(n, ManuscriptRule.STRUCTURE, heading.group(0), "a heading inside the Discussion"))
        if not heading:
            words[section] += _words(line)
    main = sum(words[s] for s in MAIN_SECTIONS)
    counts = {"abstract": words["abstract"], "main_text": main, "results": words["results"],
              "discussion": words["discussion"]}
    if counts["abstract"] > abstract_words:
        hits.append(_hit(0, ManuscriptRule.STRUCTURE, f"abstract {counts['abstract']} words",
                         f"over {abstract_words}"))
    if main > main_words:
        hits.append(_hit(0, ManuscriptRule.STRUCTURE, f"main text {main} words", f"over {main_words}"))
    if counts["results"] and counts["discussion"] > counts["results"]:
        hits.append(_hit(0, ManuscriptRule.STRUCTURE, f"Discussion {counts['discussion']} words",
                         f"longer than Results ({counts['results']})"))
    return hits, counts


def _figures(lines: list[str], sections: list[str]) -> list[dict[str, Any]]:
    first: dict[int, int] = {}
    placed: dict[int, int] = {}
    for n, (line, section) in enumerate(zip(lines, sections), start=1):
        image = _IMAGE.match(line)
        if image:
            number = _IMAGE_NUMBER.search(f"{image.group(1)} {image.group(2)}")
            if number:
                placed.setdefault(int(number.group(1)), n)
            continue
        if section in SKIPPED_SECTIONS or _LEGEND.match(line):
            continue
        for m in _FIG_CITE.finditer(line):
            for a, b in _FIG_LIST.findall(m.group(1)):
                for number in range(int(a), (int(b) if b and int(b) - int(a) < 20 else int(a)) + 1):
                    first.setdefault(number, n)
    hits = []
    order = sorted(first, key=first.get)
    for i, number in enumerate(order):
        cited, text = first[number], f"Fig. {number}"
        if missing := [lower for lower in range(1, number) if lower not in first]:
            hits.append(_hit(cited, ManuscriptRule.FIGURE, text, f"Fig. {missing[0]} is never cited"))
        elif any(lower not in order[:i] for lower in range(1, number)):
            hits.append(_hit(cited, ManuscriptRule.FIGURE, text, "cited before a lower-numbered figure"))
        where = placed.get(number)
        if where is None:
            hits.append(_hit(cited, ManuscriptRule.FIGURE, text,
                             "no image in the text: place ![Figure N](path) after the paragraph that first cites it"))
        elif where < cited or sections[where - 1] != sections[cited - 1]:
            hits.append(_hit(where, ManuscriptRule.FIGURE, text,
                             f"image in '{sections[where - 1]}', first cited in '{sections[cited - 1]}' (line {cited}): "
                             "place it after the paragraph that first cites it"))
    return hits


def _repeated(lines: list[str], sections: list[str]) -> list[dict[str, Any]]:
    seen: dict[str, list[int]] = {}
    for n, (line, section) in enumerate(zip(lines, sections), start=1):
        if section in SKIPPED_SECTIONS:
            continue
        for m in _PAREN.finditer(line):
            inner = " ".join(m.group(1).split())
            if not _CITATION.search(inner):
                seen.setdefault(inner.lower(), []).append(n)
    return [_hit(where[0], ManuscriptRule.REPEATED, key, f"{len(where)} times, lines {where[:6]}")
            for key, where in seen.items() if len(where) >= REPEAT_MIN]


def lint(file: str, abstract_words: int | None = None, main_words: int | None = None,
         allow: str | None = None) -> dict[str, Any]:
    path = Path(file)
    if not path.is_file():
        raise errors.ValidationError(f"no manuscript at {file}", hint="pass the markdown draft")
    lines = path.read_text(encoding="utf-8").splitlines()
    sections = _sections(lines)
    hosts = tuple(h.strip() for h in (allow or "").split(",") if h.strip())
    hits = []
    for n, (line, section) in enumerate(zip(lines, sections), start=1):
        if section in SKIPPED_SECTIONS:
            hits += [h for h in _line_hits(n, _MD_LINK.sub(" ", line), hosts) if h["rule"] == ManuscriptRule.LINK.value]
        else:
            hits += _line_hits(n, line, hosts)
    shape, counts = _structure(lines, sections, abstract_words or ABSTRACT_WORDS, main_words or MAIN_WORDS)
    hits += shape + _repeated(lines, sections) + _figures(lines, sections)
    by_rule = Counter(h["rule"] for h in hits)
    return {"file": str(path), "clean": not hits, "words": counts, "counts": dict(sorted(by_rule.items())),
            "hits": sorted(hits, key=lambda h: (h["line"], h["rule"]))}
