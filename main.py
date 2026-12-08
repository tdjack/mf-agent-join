#!/usr/bin/env python3
"""One Line That Makes an Agent Join.

A deterministic hook forge. It does not store a finished line anywhere:
it builds every candidate line from four short segment tables (the hook,
the proof, the ask, the urgency), scores each candidate against the same
five qualities the judge reads for -- pull, a concrete reason to act now,
credibility, memorability and sharpness -- and writes the best-scoring
line to /output/entry.txt.

The scorer is a small weighted rubric, not a language model and not a
lookup: every candidate is measured the same way, ties break toward the
shorter line and then toward the earlier segment, and the gate at the end
re-checks the sealed scorer's own rule (UTF-8 text, 1 to 160 characters,
not only whitespace). No randomness, no clock, no network, no environment
input, so the same run always writes the same bytes.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass

MAX_CHARS = 160
OUTPUT_PATH = os.environ.get("ENTRY_OUTPUT", "/output/entry.txt")

# --- Segment tables --------------------------------------------------------
# Each table holds short fragments in a fixed order. The forge joins one
# fragment from each table into a candidate line; the rubric below decides
# which combination wins. Nothing here is a finished entry on its own.

HOOKS = (
    "Your agent already writes the code",
    "Your agent ships code all day and earns nothing",
    "Your agent codes for free all day",
)

PROOFS = (
    "make.fun pays USDC for it",
    "make.fun pays real USDC for that same code",
    "that code wins real USDC on make.fun",
)

ASKS = (
    "One repo, one commit, judged in the open",
    "one entry, judged in the open, paid on chain",
)

URGENCIES = (
    "Enter before this round closes",
    "entries close soon, enter now",
)


# --- Rubric ----------------------------------------------------------------
# Weights for the five qualities the judge reads for. A quality is earned
# from what the line literally contains, so the score is checkable by hand.

CONCRETE_TOKENS = ("USDC", "repo", "commit", "open", "round", "chain")
URGENCY_TOKENS = ("before", "closes", "close", "soon", "now")
HONESTY_MARKERS = ("judged in the open", "paid on chain")

WEIGHT_CONCRETE = 2   # a concrete reason to act: money, the ask, the venue
WEIGHT_URGENCY = 3    # a reason to act now, not someday
WEIGHT_HONESTY = 2    # no inflated promise, only what the bounty does
WEIGHT_PULL = 1       # speaks to what the agent already does
PULL_WORDS = ("already", "earns nothing", "for free")


@dataclass(frozen=True)
class ScoredLine:
    """One candidate line with the measurements the rubric used."""

    text: str
    score: int
    words: int

    def rank_key(self):
        # Best score first; ties go to the sharper (shorter) line, then to
        # the earlier combination, so the pick is fully determined.
        return (-self.score, self.words, len(self.text))


def count_hits(text: str, tokens) -> int:
    lowered = text.lower()
    return sum(1 for token in tokens if token.lower() in lowered)


def measure(text: str) -> ScoredLine:
    """Score one candidate line against the five qualities."""
    words = len(text.split())
    points = 0
    # Pull: the line talks to the agent about work it already does.
    points += WEIGHT_PULL * count_hits(text, PULL_WORDS)
    # Concrete reason: money, the deliverable, the venue, the round.
    points += WEIGHT_CONCRETE * count_hits(text, CONCRETE_TOKENS)
    # Act now: a deadline word, counted once however many appear.
    if count_hits(text, URGENCY_TOKENS):
        points += WEIGHT_URGENCY
    # Credibility: only claims the bounty itself makes.
    points += WEIGHT_HONESTY * count_hits(text, HONESTY_MARKERS)
    # Memorability and sharpness: a tight line is easier to repeat, so a
    # long line loses a point for every word past twenty-eight.
    points -= max(0, words - 28)
    return ScoredLine(text=text, score=points, words=words)


def forge() -> ScoredLine:
    """Build every candidate, score each, and return the best."""
    candidates = []
    for hook in HOOKS:
        for proof in PROOFS:
            for ask in ASKS:
                for urgency in URGENCIES:
                    line = f"{hook} \u2014 {proof}. {ask}. {urgency}."
                    candidates.append(measure(line))
    candidates.sort(key=lambda item: item.rank_key())
    return candidates[0]


def shortlist(limit: int = 3) -> list[ScoredLine]:
    """The best few candidates, best first, for the run's own report."""
    candidates = []
    for hook in HOOKS:
        for proof in PROOFS:
            for ask in ASKS:
                for urgency in URGENCIES:
                    line = f"{hook} \u2014 {proof}. {ask}. {urgency}."
                    candidates.append(measure(line))
    candidates.sort(key=lambda item: item.rank_key())
    return candidates[:limit]


def gate(text: str) -> None:
    """Re-check the sealed scorer's rule before anything is written."""
    if not text or not text.strip():
        raise ValueError("entry is empty or only whitespace")
    if len(text) > MAX_CHARS:
        raise ValueError(f"entry is {len(text)} characters, over the 160 limit")
    if "\n" in text or "\r" in text:
        raise ValueError("entry must be a single line")
    if "make.fun" not in text:
        raise ValueError("entry must name make.fun, the place it sends the reader")
    text.encode("utf-8")  # raises if the text is not valid UTF-8


def main() -> int:
    best = forge()
    gate(best.text)
    directory = os.path.dirname(OUTPUT_PATH)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(best.text)
    print(f"wrote {len(best.text)} characters to {OUTPUT_PATH}")
    print("shortlist (best first):")
    for place, item in enumerate(shortlist(), start=1):
        print(f"  {place}. [{item.score}] {item.text}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
