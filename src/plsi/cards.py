"""Grok's card limits, and `plsi card pages`: one question's options laid out as a card, or as a form when they do
not fit one card, with the endings `orchestrator/conduct` (Cards) gives every multi-select."""

from __future__ import annotations

import math
from typing import Any

from pydantic import Field

from plsi.errors import ValidationError
from plsi.files import load_json
from plsi.models import Model, parse

CARD_OPTIONS = 6  # a card, and each page of a form
FORM_PAGES = 8  # a form: 2-8 pages, one question each
ALL = "All of the above"
NONE, NOT_NOW = "None of these", "Not now"
RECOMMENDED = "(recommended)"


class Group(Model):
    title: str = ""
    options: list[str] = Field(min_length=1)


class CardSpec(Model):
    """What to ask: options in groups that stay together on a page (one group when they need no grouping)."""

    question: str = Field(min_length=1, max_length=300)
    multi: bool = False
    consent: bool = False  # ends with "Not now" instead of "None of these"
    all_of_the_above: bool = True  # multi-select only
    groups: list[Group] = Field(min_length=1)


def _endings(spec: CardSpec, options: int) -> list[str]:
    none = NOT_NOW if spec.consent else NONE
    return [ALL, none] if spec.multi and spec.all_of_the_above and options >= 2 else [none]


def _first_recommended(options: list[str]) -> list[str]:
    return sorted(options, key=lambda o: not o.endswith(RECOMMENDED))


def _chunks(spec: CardSpec, options: list[str]) -> list[list[str]]:
    room = CARD_OPTIONS - len(_endings(spec, len(options)))
    if len(options) <= room:
        return [options]
    room = CARD_OPTIONS - len(_endings(spec, 2))
    size = math.ceil(len(options) / math.ceil(len(options) / room))  # pages as even as they can be
    return [options[i:i + size] for i in range(0, len(options), size)]


def layout(spec: CardSpec) -> dict[str, Any]:
    """{"card": {...}} when everything fits one card, else {"form": [pages]}; each page ends with its endings."""
    pages = []
    for group in spec.groups:
        chunks = _chunks(spec, _first_recommended(group.options))
        for n, chunk in enumerate(chunks, start=1):
            title = group.title + (f", {n} of {len(chunks)}" if len(chunks) > 1 else "")
            pages.append({"title": title, "options": [*chunk, *_endings(spec, len(chunk))]})
    flat = [o for g in spec.groups for o in g.options]
    if len(pages) == 1 or len(flat) + len(_endings(spec, len(flat))) <= CARD_OPTIONS:
        options = _first_recommended(flat)
        return {"card": {"question": spec.question, "multi": spec.multi,
                         "options": [*options, *_endings(spec, len(options))]}}
    if len(pages) > FORM_PAGES:
        raise ValidationError(f"{len(pages)} pages; a form holds {FORM_PAGES}", code="TOO_MANY_OPTIONS",
                              hint="ask fewer options, or split the question in two")
    return {"form": [{"question": f"{spec.question} ({p['title']})" if p["title"] else spec.question,
                      "multi": spec.multi, "options": p["options"]} for p in pages]}


def pages(file: str) -> dict[str, Any]:
    """`plsi card pages --file F`: the card or form for a question (JSON: question, multi, consent, groups)."""
    return layout(parse(CardSpec, load_json(file), "card"))
