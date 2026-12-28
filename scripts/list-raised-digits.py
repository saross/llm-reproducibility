#!/usr/bin/env python3
"""
list-raised-digits.py

Find raised digits that follow a number in a paper's PDFs, and say on which page.

Text taken from a PDF loses the raising, so a power or the mark of a note can run into the number
before it: 10 to the power of 4 becomes "104", and nothing in the text shows that. This looks at the
PDF itself, and changes no file. The numbers that it lists are to be read in the PDF.

It helps to find such places, and an empty list doesn't rule them out. It can't see digits in a
figure, and it names the pages that it can't read: pictures, as in a scan, pages without text, and
damaged ones. It also misses a raised digit that the PDF doesn't write straight after its number, or
that its font gives out as an ordinary one. Characters such as "²" aren't listed, since they mostly
stay as they are in extracted text.

A digit counts as raised if it stands higher than the digit written just before it, by a part of a
line. PyMuPDF has a mark of its own for raised text, but it isn't set in a table on its side, nor in
a line that begins with a raised character, such as a note.

Usage:
    venv/bin/python scripts/list-raised-digits.py <paper-slug or file.pdf> [...]

Example:
    venv/bin/python scripts/list-raised-digits.py connor-et-al-2013

A slug stands for the PDFs in that paper's folder in the corpus store, not in folders below it. The
exit status is 0 only when every page of every PDF could be read, and 1 when any could not. Pages
are counted as in the file, and the printed numbers can differ.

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
PICTURE = 0.8  # a page is a picture if pictures cover more than this part of it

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


def raised_after_numbers(page: list[Character]) -> list[str]:
    """Return the text of each place where raised digits follow a number, such as `area of 10^4`."""
    written = [n for n, it in enumerate(page) if it.text.strip()]
    found, starts = [], set()  # `starts` are the places where something raised begins
    for place in range(1, len(written)):
        before, it = page[written[place - 1]], page[written[place]]
        # "45." with a raised 12 reads as 45.12, so one point or comma may stand between them.
        digit = page[written[place - 2]] if before.text in ".," and place > 1 else before
        rise = (it.height - before.height) / before.size
        if not digit.text.isdecimal() or not RISE[0] <= rise <= RISE[1]:
            continue
        raised, last = "", before  # with all that follows beside it, such as "-06"
        for other in (page[n] for n in written[place:]):
            fits = other.text.isdecimal() or other.text in f"{SIGNS}.,"
            beside = abs(other.start - last.end) <= GAP * before.size
            level = abs(other.height - it.height) <= 0.15 * it.size
            if not (fits and beside and level):
                break
            raised, last = raised + other.text, other
        raised = raised.rstrip(".,")
        if raised.strip(SIGNS):  # a sign alone is an ion's charge
            starts.add(written[place])
            line = [n for n in range(written[place]) if page[n].line == before.line]
            text = "".join("^" * (n in starts) + page[n].text for n in line)
            found.append(f"{text.rstrip()[-40:].lstrip()}^{raised}")
    return found


def is_picture(page: pymupdf.Page) -> bool:
    """Say whether pictures cover a page, as in a scan. Its text is then what a machine read."""
    whole = page.rect * page.derotation_matrix  # the pictures' places are those before turning
    boxes = [pymupdf.Rect(image["bbox"]) & whole for image in page.get_image_info()]
    return sum(abs(box) for box in boxes if not box.is_empty) > PICTURE * abs(whole)


def complaints() -> list[str]:
    """Return what MuPDF has said since it was last asked, but for a harmless remark on fonts."""
    said = pymupdf.TOOLS.mupdf_warnings(reset=True).splitlines()
    return [line for line in said if "bogus font" not in line]


def look_at(file: Path) -> tuple[list[tuple[int, str]], list[int], int]:
    """Return a PDF's raised digits with their pages, the pages it can't read, and their count."""
    found, unread = [], []
    complaints()  # those of another file
    with pymupdf.open(file) as document:
        for number, page in enumerate(document, start=1):
            characters = characters_of(page)
            blank = not any(it.text.strip() for it in characters)
            if is_picture(page) or blank or complaints():
                unread.append(number)
            else:
                found += [(number, text) for text in raised_after_numbers(characters)]
        if not len(document):
            raise ValueError("it has no pages")
        return found, unread, len(document)


def report(file: Path) -> bool:
    """Print what there is to say about one PDF. Returns whether every page could be read."""
    title = f"{file.parent.name}/{file.name}"
    try:
        found, unread, pages = look_at(file)
    except Exception as error:  # noqa: BLE001 - of many kinds, and one file must not stop the others
        print(f"{title}: NOT CHECKED, since it can't be read ({error})")
        return False
    read = pages - len(unread)
    print(f"{title}: {len(found) or 'none'} found in the text of {read} of {pages} pages")
    for page, text in found:
        print(f"  PDF page {page}: {text}")
    if found:
        print("  FOR THE ASSESSOR: read these numbers in the PDF. Extracted text can say 104.")
    if unread:
        where = ", ".join(map(str, unread))
        print(f"  LOOK AT THESE PAGES YOURSELF: {where} (pictures, no text, or damaged)")
    return not unread


def main(papers: list[str]) -> int:
    """Report on each paper, by slug or path, and return the exit status."""
    if not papers or papers[0].startswith("-"):
        print(__doc__)
        return 2
    root = Path(os.environ.get("CORPUS_ROOT") or DEFAULT_CORPUS_ROOT).expanduser()
    pymupdf.TOOLS.mupdf_display_errors(False)  # they are reported, by page
    print("Raised digits that follow a number. An empty list doesn't rule them out, and digits in")
    print("figures can't be seen.")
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
