"""The HLT vocabulary: what a contributor's bot sends to the Human Longevity Therapeutics server."""

from __future__ import annotations

from enum import StrEnum

__all__ = ["HltAction"]


class HltAction(StrEnum):
    """One payload file, one action (`plsi hlt check/send`)."""

    RESEARCH = "research"  # the first version of an empty item (Explorer)
    ACCEPT = "accept"  # a vote for the current version (Challenger)
    REJECT = "reject"  # a vote against it, each reason {target, category, text} (Challenger)
    REWORK = "rework"  # an improved version that marks every open issue (Explorer)
    SUGGEST = "suggest"  # a compound the user proposes (Explorer)
    REQUEST_UPDATE = "request_update"  # reopen a published compound: a new use, a new paper, a mistake (Explorer)
    FLAG = "flag"  # the drug doesn't belong in HLT (a weapon, a pure poison), at any stage (Challenger or Explorer)
