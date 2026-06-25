"""Counting primitives for the wordfreq command line tool.

Three concerns stay apart: tokenizing raw text, accumulating counts in
:class:`Tally`, and ordering the final table. Ordering is fully
determined by the input: rows sort by descending count and ties fall
back to the position of the first occurrence, so two runs over the same
files produce identical output.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Iterator

TOKEN_RE = re.compile(r"[^\W_]+(?:['\u2019][^\W_]+)*", re.UNICODE)


@dataclass(frozen=True)
class Count:
    """One row of the frequency table."""

    word: str
    count: int
    first_seen: int

    def as_dict(self) -> dict:
        """Return the JSON-friendly projection of the row."""
        return {"word": self.word, "count": self.count}


@dataclass
class Tally:
    """Accumulator keyed by token, remembering first-appearance order."""

    counts: dict = field(default_factory=dict)
    order: dict = field(default_factory=dict)
    tokens: int = 0

    def add(self, token: str) -> None:
        """Record one occurrence of ``token``."""
        if token not in self.counts:
            self.counts[token] = 0
            self.order[token] = len(self.order)
        self.counts[token] += 1
        self.tokens += 1

    def merge(self, other: "Tally") -> None:
        """Fold ``other`` into this tally, keeping the earlier positions."""
        for token in sorted(other.order, key=other.order.__getitem__):
            if token not in self.order:
                self.order[token] = len(self.order)
            self.counts[token] = self.counts.get(token, 0) + other.counts[token]
        self.tokens += other.tokens

    def rows(self) -> list:
        """Return every row ordered by count, then first appearance."""
        rows = [Count(token, n, self.order[token]) for token, n in self.counts.items()]
        rows.sort(key=lambda row: (-row.count, row.first_seen))
        return rows

    @property
    def unique(self) -> int:
        """Number of distinct tokens seen so far."""
        return len(self.counts)


def tokenize(text: str, min_length: int = 1) -> Iterator[str]:
    """Yield lowercase tokens from ``text``.

    Punctuation separates tokens, but an apostrophe inside a word is
    kept, so ``don't`` stays a single token. Tokens shorter than
    ``min_length`` are skipped.
    """
    for match in TOKEN_RE.finditer(text.lower()):
        token = match.group(0)
        if len(token) >= min_length:
            yield token


def count_text(text: str, min_length: int = 1) -> Tally:
    """Count tokens in a single string."""
    tally = Tally()
    for token in tokenize(text, min_length):
        tally.add(token)
    return tally


def count_words(paths: Iterable[Path], min_length: int = 1) -> Tally:
    """Count tokens across ``paths`` in the order they are given."""
    tally = Tally()
    for path in paths:
        text = Path(path).read_text(encoding="utf-8", errors="replace")
        tally.merge(count_text(text, min_length))
    return tally


def top_counts(tally: Tally, limit: int = 20) -> list:
    """Return at most ``limit`` rows; ``limit <= 0`` returns them all."""
    rows = tally.rows()
    if limit <= 0:
        return rows
    return rows[:limit]
