#!/usr/bin/env python3
"""
list-raised-digits.py

List every raised digit that follows a number in a paper's PDFs, by page.

Text taken from a PDF loses the raising, so a power or the mark of a note can run into the number
before it: 10 to the power of 4 becomes "104", and nothing in the text shows that. This looks at the
PDF itself, before a paper is assessed, and ends with a line for the assessor, who then reads those
numbers from the page. It changes no file.

A digit counts as raised if it stands higher than the digit written just before it, by a part of a
line. PyMuPDF has a mark of its own for raised text, but it isn't set in a table on its side, nor in
a line that begins with a raised character, such as a note.

Not listed: digits in a picture or a scan, whose pages are named; characters that are raised in
themselves, such as "²", which mostly stay as they are in extracted text; and a raised digit that
the PDF doesn't write straight after its number, which is rare.

Usage:
    venv/bin/python scripts/list-raised-digits.py <paper-slug or file.pdf> [...]

Example:
    venv/bin/python scripts/list-raised-digits.py connor-et-al-2013

A slug stands for the PDFs in that paper's folder in the corpus store, not in folders below it. The
exit status is 0 when each PDF could be read, whatever was found, and 1 when one could not be, or is
mostly pictures. Pages are counted as in the file, and the printed numbers can differ.

Author: Shawn A. Ross, with Claude (Opus 5.6)
Date: 2026-12-26
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import NamedTuple

import pymupdf

DEFAULT_CORPUS_ROOT = "~/corpora/llm-reproducibility"
SIGNS = "-+\u2010\u2011\u2212\u2013"  # also as true hyphens, a minus, and an en dash
PICTURE = 0.8  # a page is a picture if one covers more than this part of it

# What makes a digit raised, in parts of the size of the digit before it.
RISE = (0.12, 0.95)  # this much higher: more than jitter, and less than a line
GAP = 0.4  # at most this far from its end: touching, or after one space


class Character(NamedTuple):
    """A character as it stands on the page, measured along its own line of writing."""

    text: str
    line: int
    start: float
    end: float
    height: float  # of its baseline, upwards
    size: float


def characters_of(page: pymupdf.Page) -> list[Character]:
    """Return a page's characters in the order in which they are written."""
    made = []
    blocks = page.get_text("rawdict")["blocks"]
    for number, line in enumerate(line for block in blocks for line in block.get("lines", [])):
        x, y = line["dir"]  # (1, 0) for ordinary text, and (0, -1) for text that runs up the page
        for span in line["spans"]:
            for item in span["chars"]:
                left, top, right, bottom = item["bbox"]
                start, end = sorted((left * x + top * y, right * x + bottom * y))
                height = item["origin"][0] * y - item["origin"][1] * x
                made.append(Character(item["c"], number, start, end, height, span["size"]))
    return made


def is_raised(it: Character, before: Character) -> bool:
    """Say whether a character stands raised, directly after another."""
    return (
        abs(it.start - before.end) <= GAP * before.size
        and RISE[0] <= (it.height - before.height) / before.size <= RISE[1]
    )


def raised_after_numbers(page: list[Character]) -> list[str]:
    """Return the text of each place where raised digits follow a number, such as `area of 10^4`."""
    written = [n for n, it in enumerate(page) if it.text.strip()]
    found, starts = [], set()  # `starts` are the places where something raised begins
    for place in range(1, len(written)):
        before, it = page[written[place - 1]], page[written[place]]
        # "45." with a raised 12 reads as 45.12, so one point or comma may stand between them.
        digit = page[written[place - 2]] if before.text in ".," and place > 1 else before
        if not digit.text.isdecimal() or not is_raised(it, before):
            continue
        raised = ""  # with all that follows at the same height, such as "-06"
        for other in (page[n] for n in written[place:]):
            level = abs(other.height - it.height) < 0.05 * it.size
            if not level or not (other.text.isdecimal() or other.text in SIGNS):
                break
            raised += other.text
        if raised.strip(SIGNS):  # a sign alone is an ion's charge
            starts.add(written[place])
            line = [n for n in range(written[place]) if page[n].line == before.line]
            text = "".join("^" * (n in starts) + page[n].text for n in line)
            found.append(f"{text.rstrip()[-40:].lstrip()}^{raised}")
    return found


def is_picture(page: pymupdf.Page) -> bool:
    """Say whether a page is a picture, as in a scan. Its text is then what a machine read there."""
    sizes = [pymupdf.Rect(image["bbox"]) & page.rect for image in page.get_image_info()]
    return any(abs(size) > PICTURE * abs(page.rect) for size in sizes if not size.is_empty)


def look_at(file: Path) -> tuple[list[tuple[int, str]], list[int], int]:
    """Return a PDF's raised digits with their pages, the pages that can't be seen, and how many."""
    found, unseen = [], []
    with pymupdf.open(file) as document:
        for number, page in enumerate(document, start=1):
            characters = characters_of(page)
            found += [(number, text) for text in raised_after_numbers(characters)]
            if is_picture(page) or not any(it.text.strip() for it in characters):
                unseen.append(number)
        return found, unseen, len(document)


def report(file: Path) -> bool:
    """Print what there is to say about one PDF. Returns whether it could be checked."""
    title = f"{file.parent.name}/{file.name}"
    try:
        found, unseen, pages = look_at(file)
    except Exception as error:  # noqa: BLE001 - of many kinds, and one file must not stop the others
        print(f"{title}: NOT CHECKED, since it can't be read ({error})")
        return False
    checked = len(unseen) <= pages / 2
    if checked:
        print(f"{title}: raised digits after a number: {len(found) or 'none'}")
    else:
        print(f"{title}: NOT CHECKED, since it is mostly pictures. It may be a scan")
    for page, text in found:
        print(f"  PDF page {page}: {text}")
    if found:
        where = ", ".join(str(page) for page in sorted({page for page, _ in found}))
        print(f"  FOR THE ASSESSOR: read these numbers in the PDF itself, on PDF page {where}.")
        print("  In extracted text the raised digits can stand as part of the number: 10^4 as 104.")
    if unseen:
        print(f"  Not seen, since they are pictures or have no text: {', '.join(map(str, unseen))}")
    return checked


def main(papers: list[str]) -> int:
    """Report on each paper, by slug or path, and return the exit status."""
    if not papers or papers[0].startswith("-"):
        print(__doc__)
        return 2
    root = Path(os.environ.get("CORPUS_ROOT") or DEFAULT_CORPUS_ROOT).expanduser()
    checked = []
    for name in papers:
        is_file = name.lower().endswith(".pdf")
        files = [Path(name)] if is_file else sorted((root / name).glob("*.[pP][dD][fF]"))
        if not files:
            print(f"{name}: NOT CHECKED, since the corpus store has no PDF for it")
        checked += [report(file) for file in files] or [False]
    return 0 if all(checked) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
