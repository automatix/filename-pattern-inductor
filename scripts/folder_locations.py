#!/usr/bin/env python3
"""Format check for the optional `Folder locations` lines of a rule file.

Such a line names every place one folder can have, e.g. a year folder that is
moved into an archive later:

    - **Folder locations:** `<DocsRoot>/<YYYY>/`, `<DocsRoot>/Archive/<YYYY>/`

The consumer (the `files-organizer` skill, `folder_locations` in its
`scripts/rules.py`) skips a line it cannot use, or does not recognize it at all
when the label is misspelled. This check is stricter on purpose: it reports
both before the file is saved. A file without the line is valid.

`save_versioned_result.py` runs this check on every file it saves.

Usage:
    python folder_locations.py <rule file>    exit 0 if valid, else 1 with one
                                              error per line on stderr
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from paths import path_arg

LABEL = "**Folder locations:**"

_LINE_RE = re.compile(r"^\s*(?:[-*]\s+)?" + re.escape(LABEL) + r"(.*)$")
# Anything that is evidently meant as the line: other case, singular, other or no emphasis.
_LOOKALIKE_RE = re.compile(r"^\s*(?:[-*+]\s+)?[*_]*folder\s+locations?[*_]*\s*:", re.IGNORECASE)
_RULES_HEADING_RE = re.compile(r"^#{1,6}\s+abstract rules\s*$", re.IGNORECASE)
_SPAN_RE = re.compile(r"`([^`]+)`")
_ROOT_RE = re.compile(r"<[A-Za-z][A-Za-z0-9]*>(?=/|$)")
_PLACEHOLDER_RE = re.compile(r"<([^<>]+)>")


def _check_places(rest: str) -> list[str]:
    """Return the problems of one line, given the text after its label."""
    places = [span.strip().replace("\\", "/").rstrip("/") for span in _SPAN_RE.findall(rest)]
    problems = []
    if _SPAN_RE.sub("", rest).strip(" \t,"):
        problems.append("only comma-separated paths may follow the label, each in its own backticks")
    if len(places) < 2:
        problems.append(f"needs at least two paths in backticks, found {len(places)}")
    for place in places:
        if not _ROOT_RE.match(place):
            problems.append(
                f"path must start with a root placeholder such as <DocsRoot> (letters and digits only): {place}"
            )
    if len({frozenset(_PLACEHOLDER_RE.findall(place)) for place in places}) > 1:
        problems.append("all paths must contain the same placeholders")
    if len({place.casefold() for place in places}) < len(places):
        problems.append("the same path is listed twice")
    return problems


def check(text: str) -> list[str]:
    """Return one message per problem in `text`; empty if it is valid."""
    errors = []
    in_rules = False
    for number, line in enumerate(text.splitlines(), 1):
        if _RULES_HEADING_RE.match(line):
            in_rules = True
        match = _LINE_RE.match(line)
        if match:
            problems = _check_places(match.group(1))
            if in_rules:
                problems.append("the line must stand before the 'Abstract rules' heading")
        elif _LOOKALIKE_RE.match(line):
            problems = [f"the label must read exactly {LABEL}"]
        else:
            continue
        errors += [f"line {number}: folder locations: {problem}" for problem in problems]
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("file", type=path_arg)
    args = parser.parse_args()

    try:
        text = Path(args.file).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        print(f"error: could not read file: {exc}", file=sys.stderr)
        return 1

    errors = check(text)
    for error in errors:
        print(f"error: {error}", file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
