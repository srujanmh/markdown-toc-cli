#!/usr/bin/env python3
"""mdtoc - generate a GitHub-style table of contents for Markdown files.

Usage:
    python mdtoc.py README.md                 # print the TOC
    python mdtoc.py README.md --write         # insert/update TOC between markers
    python mdtoc.py README.md --min 2 --max 3 # only h2..h3
    python mdtoc.py README.md --check         # exit 1 if the TOC is stale (CI)

The TOC is placed between these markers when using --write or --check:
    <!-- toc -->
    <!-- tocstop -->
"""
from __future__ import annotations

import argparse
import re
import sys
import unicodedata
from dataclasses import dataclass
from pathlib import Path

START_MARKER = "<!-- toc -->"
END_MARKER = "<!-- tocstop -->"

_ATX = re.compile(r"^ {0,3}(#{1,6})[ \t]+(.+?)[ \t]*#*[ \t]*$")
_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
_SETEXT = re.compile(r"^ {0,3}(=+|-+)[ \t]*$")


@dataclass(frozen=True)
class Heading:
    level: int
    text: str
    anchor: str


def strip_inline(text: str) -> str:
    """Remove common inline Markdown so the TOC shows plain text."""
    text = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", text)  # images
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)  # links
    text = re.sub(r"`([^`]*)`", r"\1", text)  # inline code
    text = re.sub(r"(\*\*|__)(.+?)\1", r"\2", text)  # bold
    text = re.sub(r"(?<![\w*])([*_])(.+?)\1(?![\w*])", r"\2", text)  # italic
    text = re.sub(r"<[^>]+>", "", text)  # inline HTML
    return text.strip()


def slugify(text: str) -> str:
    """Mimic GitHub's heading anchor algorithm."""
    text = strip_inline(text).lower()
    out = []
    for ch in text:
        if ch in " -":
            out.append("-" if ch == " " else ch)
        elif ch == "_" or ch.isalnum() or unicodedata.category(ch).startswith("M"):
            out.append(ch)
    return "".join(out)


def parse_headings(markdown: str, min_level: int = 1, max_level: int = 6) -> list[Heading]:
    """Return headings in document order, skipping fenced code and the TOC block."""
    headings: list[Heading] = []
    seen: dict[str, int] = {}
    fence: str | None = None
    in_toc = False
    prev_line = ""

    def add(level: int, raw: str) -> None:
        base = slugify(raw)
        n = seen.get(base, 0)
        seen[base] = n + 1
        anchor = base if n == 0 else f"{base}-{n}"
        if min_level <= level <= max_level:
            headings.append(Heading(level, strip_inline(raw), anchor))

    for line in markdown.splitlines():
        stripped = line.strip()
        if fence:
            if stripped.startswith(fence[0] * len(fence)) and set(stripped) <= {fence[0]}:
                fence = None
            prev_line = ""
            continue
        m = _FENCE.match(line)
        if m:
            fence = m.group(1)
            prev_line = ""
            continue
        if stripped == START_MARKER:
            in_toc = True
            continue
        if stripped == END_MARKER:
            in_toc = False
            prev_line = ""
            continue
        if in_toc:
            continue

        m = _ATX.match(line)
        if m:
            add(len(m.group(1)), m.group(2))
            prev_line = ""
            continue
        s = _SETEXT.match(line)
        if s and prev_line.strip() and not _ATX.match(prev_line):
            add(1 if s.group(1)[0] == "=" else 2, prev_line.strip())
            prev_line = ""
            continue
        prev_line = line
    return headings


def render_toc(headings: list[Heading], bullet: str = "-") -> str:
    if not headings:
        return ""
    base = min(h.level for h in headings)
    lines = [f"{'  ' * (h.level - base)}{bullet} [{h.text}](#{h.anchor})" for h in headings]
    return "\n".join(lines)


def insert_toc(markdown: str, toc: str) -> str:
    """Replace the content between the markers with `toc`."""
    start = markdown.find(START_MARKER)
    end = markdown.find(END_MARKER, start + 1)
    if start == -1 or end == -1:
        raise ValueError(f"markers not found: add {START_MARKER} and {END_MARKER} to the file")
    head = markdown[: start + len(START_MARKER)]
    tail = markdown[end:]
    return f"{head}\n\n{toc}\n\n{tail}"


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="mdtoc", description="Generate a table of contents for a Markdown file.")
    p.add_argument("file", type=Path, help="Markdown file to read")
    p.add_argument("--min", dest="min_level", type=int, default=2, help="smallest heading level to include (default 2)")
    p.add_argument("--max", dest="max_level", type=int, default=4, help="largest heading level to include (default 4)")
    p.add_argument("--bullet", choices=["-", "*", "+"], default="-", help="list bullet (default -)")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="update the TOC between the markers in place")
    mode.add_argument("--check", action="store_true", help="exit 1 if the TOC between the markers is out of date")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if not 1 <= args.min_level <= args.max_level <= 6:
        print("error: need 1 <= --min <= --max <= 6", file=sys.stderr)
        return 2
    try:
        text = args.file.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    toc = render_toc(parse_headings(text, args.min_level, args.max_level), args.bullet)

    if not (args.write or args.check):
        print(toc)
        return 0
    try:
        updated = insert_toc(text, toc)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.check:
        if updated != text:
            print(f"{args.file}: table of contents is out of date (run with --write)", file=sys.stderr)
            return 1
        print(f"{args.file}: table of contents is up to date")
        return 0
    if updated != text:
        args.file.write_text(updated, encoding="utf-8")
        print(f"{args.file}: table of contents updated")
    else:
        print(f"{args.file}: already up to date")
    return 0


if __name__ == "__main__":
    sys.exit(main())
