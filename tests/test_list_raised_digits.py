#!/usr/bin/env python3
"""Unit tests for ``scripts/list-raised-digits.py``, on small PDFs that are drawn for them.

The last test reads two papers from the corpus store, and is skipped where there is none. All are
skipped where PyMuPDF isn't installed, as in the hook's fallback without a venv.

Run: ``venv/bin/python -m pytest tests/test_list_raised_digits.py -q``
"""

from __future__ import annotations

import contextlib
import importlib.machinery
import importlib.util
import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

try:
    import pymupdf
except ImportError as error:
    raise unittest.SkipTest("needs PyMuPDF (requirements.txt)") from error

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "list-raised-digits.py"
_loader = importlib.machinery.SourceFileLoader("list_raised_digits", str(SCRIPT))
script = importlib.util.module_from_spec(importlib.util.spec_from_loader(_loader.name, _loader))
_loader.exec_module(script)

STORE = Path(script.DEFAULT_CORPUS_ROOT).expanduser()
POWER = (("about 10", 11, 0), ("4", 7, 5))
LISTED = [  # pieces of text, each with its size and how far it is raised; and what is listed
    (POWER, ["about 10^4"]),
    ([("p = 2.67 x 10", 11, 0), ("-06", 7, 5), (".", 11, 0)], ["p = 2.67 x 10^-06"]),
    ([("in 2013", 11, 0), ("12", 7, 4)], ["in 2013^12"]),  # the mark of a note
    ([*POWER, ("-10", 11, 0), ("5", 7, 5)], ["about 10^4", "about 10^4-10^5"]),
    ([("of 1479 ", 8, 0), ("14", 6, 3.5), ("C dates", 8, 0)], ["of 1479^14"]),
    ([("x10", 11, 0), ("-", 7, 5), ("06", 7, 5)], ["x10^-06"]),  # in two pieces
    ([("1", 7, 5), (" See 10", 11, 0), ("4", 7, 5)], ["1 See 10^4"]),  # the line begins raised
    ([("Title 7", 11, 30), *POWER], ["about 10^4"]),  # another line stands above
    ([*POWER, ("0 km", 11, 0)], ["about 10^4"]),
    ([("word " * 12 + "10", 7, 0), ("4", 5, 3)], ["rd " + "word " * 7 + "10^4"]),
    ([("about 10", 11, 0), ("4", 11, 4)], ["about 10^4"]),  # raised, and not made smaller
    ([("an area of 104 km", 11, 0)], []),
    ([("a sample of 45.", 11, 0), ("12", 7, 4)], ["a sample of 45.^12"]),  # reads as 45.12
    ([("in 2013,", 11, 0), ("8", 7, 4)], ["in 2013,^8"]),
    ([("the end.", 11, 0), ("12", 7, 4)], []),
    ([("(v.753)", 11, 0), ("33", 7, 5)], []),  # a bracket keeps them apart
    ([("x10", 11, 0), ("4", 7, -2)], []),  # lowered
    ([("5 km", 11, 0), ("2", 7, 5)], []),  # after a letter it can't join a number
    ([("5", 11, 0), ("-", 7, 5), (" ions", 11, 0)], []),
    ([("10", 11, 0), ("4", 9, 14)], []),  # the line above
    ([("5      ", 11, 0), ("4", 7, 5)], []),  # the next column
]


def draw(path: Path, *pieces: tuple[str, float, float], sideways: bool = False) -> Path:
    """Draw pieces of text one after another, and add a page without text."""
    with pymupdf.open() as document:
        page, along = document.new_page(), 72.0
        for text, size, raised in pieces:
            place = (200 - raised, 700 - along) if sideways else (along, 200 - raised)
            page.insert_text(place, text, fontsize=size, rotate=90 if sideways else 0)
            along += pymupdf.get_text_length(text, fontsize=size)
        document.new_page()
        document.save(path)
    return path


def run(*papers: str) -> tuple[int, str]:
    """Run the script. Returns its exit status and what it says."""
    with contextlib.redirect_stdout(io.StringIO()) as said:
        status = script.main(list(papers))
    return status, said.getvalue()


class ListRaisedDigits(unittest.TestCase):
    """What is found in one PDF, and what is said about several."""

    def setUp(self) -> None:
        """Make an empty folder, which is also the corpus store."""
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        real = str(STORE) if self._testMethodName.endswith("that_have_them") else folder.name
        store = mock.patch.dict(os.environ, {"CORPUS_ROOT": real})
        store.start()
        self.addCleanup(store.stop)

    def test_what_is_listed(self) -> None:
        for sideways in (False, True):
            for pieces, listed in LISTED:
                with self.subTest(pieces=pieces, sideways=sideways):
                    file = draw(self.folder / "a.pdf", *pieces, sideways=sideways)
                    self.assertEqual(script.look_at(file), ([(1, it) for it in listed], [2], 2))

    def test_the_limits_and_the_signs(self) -> None:
        """How far a raised digit may stand from the number, and how high, in parts of its size."""
        cases = [(0, 0.15, 1), (0, 0.08, 0), (0, 0.9, 1), (0, 1.0, 0)]
        cases += [(0.35, 0.4, 1), (0.45, 0.4, 0), (-0.35, 0.4, 1), (-0.45, 0.4, 0)]
        for sign in ("", *"-+\u2010\u2011\u2212\u2013"):
            for gap, rise, count in cases:
                with self.subTest(sign=sign, gap=gap, rise=rise):
                    page = [script.Character("7", 0, 0, 10, 0, 10)]
                    for n, text in enumerate(sign + "4"):
                        start = 10 + 10 * gap + 6 * n
                        page.append(script.Character(text, 0, start, start + 6, 10 * rise, 6))
                    self.assertEqual(script.raised_after_numbers(page), [f"7^{sign}4"] * count)

    def test_a_scan_with_text_behind_it(self) -> None:
        """Its text is what a machine read, and "104" there says nothing of what the page shows."""
        picture = pymupdf.Pixmap(pymupdf.csGRAY, pymupdf.IRect(0, 0, 9, 9))
        for texts, expected in ((2, 0), (0, 1)):  # besides page 1, and page 2, which is empty
            with pymupdf.open(draw(self.folder / "a.pdf", *POWER)) as document:
                page = document.new_page()
                page.insert_image(page.rect, pixmap=picture, keep_proportion=False)
                page.insert_text((72, 200), "about 104", render_mode=3)
                for _ in range(texts):
                    document.new_page().insert_text((72, 200), "about 104")
                document.save(self.folder / "b.pdf")
            status, said = run(str(self.folder / "b.pdf"))
            self.assertEqual((status, said.count("NOT CHECKED")), (expected, expected))
            self.assertIn("pictures or have no text: 2, 3\n", said)

    def test_the_papers_of_the_store(self) -> None:
        (self.folder / "ash-2020").mkdir()
        draw(self.folder / "ash-2020" / "vor.pdf", *POWER)
        draw(self.folder / "ash-2020" / "supplement-1.PDF", ("about 104", 11, 0))
        status, said = run("ash-2020")
        self.assertEqual(status, 0)
        self.assertIn("ash-2020/supplement-1.PDF: raised digits after a number: none", said)
        self.assertIn("vor.pdf: raised digits after a number: 1\n  PDF page 1: about 10^4\n", said)
        self.assertEqual(said.count("FOR THE ASSESSOR"), 1)
        self.assertIn("in the PDF itself, on PDF page 1.", said)
        self.assertEqual(said.count("pictures or have no text: 2"), 2)

    def test_what_can_not_be_checked_is_said(self) -> None:
        """And it doesn't stop the others."""
        scan, broken = draw(self.folder / "scan.pdf"), self.folder / "broken.pdf"
        broken.write_bytes(b"%PDF-1.4 no more than this")
        sound = draw(self.folder / "sound.pdf", *POWER)
        for name in ("no-such-paper", str(broken), str(scan)):
            status, said = run(name, str(sound))
            self.assertEqual((status, said.count("NOT CHECKED")), (1, 1), name)
            self.assertIn("PDF page 1: about 10^4", said)
        self.assertEqual(run()[0], 2)

    @unittest.skipUnless((STORE / "connor-et-al-2013").is_dir(), "no corpus store here")
    def test_two_papers_that_have_them(self) -> None:
        """In the second, the minus and the digits of the power are separate pieces of text."""
        found = script.look_at(STORE / "connor-et-al-2013" / "vor.pdf")[0]
        self.assertEqual([page for page, _ in found], [10, 10, 10, 13, 13])
        self.assertTrue(found[0][1].endswith("0.15×10^-6") and found[-1][1].endswith("~10^4–10^5"))
        ((page, text),) = script.look_at(STORE / "marwick-2025" / "vor.pdf")[0]
        self.assertTrue(page == 3 and text.endswith("2.67 × 10^−06"))
        self.assertEqual(run("ross-et-al-2009")[0], 1)  # a scan


if __name__ == "__main__":
    unittest.main()
