"""Command line front end for wordfreq."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from wordfreq.core import count_words, top_counts

DEFAULT_TOP = 20
GLOB_CHARS = "*?["


def expand(patterns) -> list:
    """Expand shell-style globs into a sorted list of regular files."""
    paths = []
    for pattern in patterns:
        if any(ch in pattern for ch in GLOB_CHARS):
            candidate = Path(pattern)
            matches = sorted(p for p in candidate.parent.glob(candidate.name) if p.is_file())
            if not matches:
                raise FileNotFoundError(f"no files match {pattern}")
            paths.extend(matches)
            continue
        candidate = Path(pattern)
        if not candidate.is_file():
            raise FileNotFoundError(f"not a regular file: {pattern}")
        paths.append(candidate)
    return paths


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser used by :func:`main`."""
    parser = argparse.ArgumentParser(
        prog="wordfreq",
        description="Count words in text files and print the most frequent ones.",
    )
    parser.add_argument(
        "paths",
        nargs="+",
        metavar="FILE",
        help="text file or shell-style glob",
    )
    parser.add_argument(
        "--top",
        type=int,
        default=DEFAULT_TOP,
        metavar="N",
        help=f"rows to print, 0 for all (default: {DEFAULT_TOP})",
    )
    parser.add_argument(
        "--min-length",
        type=int,
        default=1,
        metavar="N",
        help="drop tokens shorter than N characters (default: 1)",
    )
    parser.add_argument("--json", action="store_true", help="emit JSON instead of the table")
    parser.add_argument("--quiet", action="store_true", help="suppress the summary line")
    return parser


def render_table(rows) -> list:
    """Format rows as a right-aligned count followed by the token."""
    return [f"{row.count:>6}  {row.word}" for row in rows]


def main(argv=None) -> int:
    """Run the tool and return a process exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.top < 0:
        parser.error("--top must be zero or greater")
    if args.min_length < 1:
        parser.error("--min-length must be at least 1")
    try:
        paths = expand(args.paths)
    except FileNotFoundError as exc:
        print(f"wordfreq: {exc}", file=sys.stderr)
        return 2
    tally = count_words(paths, args.min_length)
    rows = top_counts(tally, args.top)
    if args.json:
        payload = {
            "files": [str(path) for path in paths],
            "tokens": tally.tokens,
            "rows": [row.as_dict() for row in rows],
        }
        print(json.dumps(payload, indent=2))
    else:
        for line in render_table(rows):
            print(line)
    if not args.quiet:
        print(
            f"{tally.unique} unique words, {tally.tokens} tokens from {len(paths)} file(s)",
            file=sys.stderr,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
