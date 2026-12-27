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


def draw(
    path: Path, *pieces: tuple[str, float, float], sideways: bool = False, blank: bool = True
) -> Path:
    """Draw pieces of text one after another, and add a page without text unless told not to."""
    with pymupdf.open() as document:
        page, along = document.new_page(), 72.0
        for text, size, raised in pieces:
            place = (200 - raised, 700 - along) if sideways else (along, 200 - raised)
            page.insert_text(place, text, fontsize=size, rotate=90 if sideways else 0)
            along += pymupdf.get_text_length(text, fontsize=size)
        if blank:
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

    def place(self, *pieces: tuple[str, float, float]) -> list[str]:
        """Return what is listed for characters that are placed by hand, after a 7 of size 10."""
        page = [script.Character("7", 0, 0, 10, 0, 10)]
        for text, start, height in pieces:
            page.append(script.Character(text, 0, start, start + 4, height, 6))
        return script.raised_after_numbers(page)

    def test_the_limits_and_the_signs(self) -> None:
        """How far a raised digit may stand from the number, and how high, in parts of its size."""
        cases = [(0, 0.15, 1), (0, 0.08, 0), (0, 0.9, 1), (0, 1.0, 0)]
        cases += [(0.35, 0.4, 1), (0.45, 0.4, 0), (-0.35, 0.4, 1), (-0.45, 0.4, 0)]
        for sign in ("", *"-+\u2010\u2011\u2212\u2013"):
            for gap, rise, count in cases:
                with self.subTest(sign=sign, gap=gap, rise=rise):
                    start, text = 10 + 10 * gap, f"{sign}4"
                    pieces = [(it, start + 4 * n, 10 * rise) for n, it in enumerate(text)]
                    self.assertEqual(self.place(*pieces), [f"7^{text}"] * count)

    def test_what_belongs_to_the_raised_part(self) -> None:
        self.assertEqual(self.place(("-", 10, 4), ("6", 14, 3.5)), ["7^-6"])  # not quite level
        self.assertEqual(self.place(("4", 10, 4), ("2", 200, 4)), ["7^4"])  # another column
        whole = [(it, 10 + 4 * n, 4) for n, it in enumerate("-4.5")]
        self.assertEqual(self.place(*whole), ["7^-4.5"])
        self.assertEqual(self.place(("4", 10, 4), (".", 14, 4)), ["7^4"])

    def test_pages_that_can_not_be_read(self) -> None:
        """Each is named, and none may pass for a page without raised digits."""
        picture = pymupdf.Pixmap(pymupdf.csGRAY, pymupdf.IRect(0, 0, 9, 9))
        whole, left, right = (0, 0, 600, 900), (0, 0, 300, 900), (300, 0, 600, 900)
        for boxes, rotation, seen in (
            ([whole], 0, False),
            ([whole], 90, False),
            ([left, right], 0, False),
            ([left, right], 270, False),
            ([left], 0, True),
        ):
            with self.subTest(boxes=boxes, rotation=rotation), pymupdf.open() as document:
                page = document.new_page(width=600, height=900)
                page.insert_text((72, 200), "about 104", render_mode=3)
                for box in boxes:
                    page.insert_image(box, pixmap=picture, keep_proportion=False)
                page.set_rotation(rotation)
                document.save(self.folder / "a.pdf")
                status, said = run(str(self.folder / "a.pdf"))
                self.assertEqual(status, 0 if seen else 1)
                self.assertIn(f"none found in the text of {int(seen)} of 1 pages", said)
                self.assertEqual(said.count("LOOK AT THESE PAGES YOURSELF: 1 "), int(not seen))

    def test_a_page_that_breaks_off(self) -> None:
        """PyMuPDF returns what comes before the damage, and says no more than a warning."""
        with pymupdf.open() as document:
            for _ in range(2):
                document.new_page().insert_text((72, 200), "about 104")
            document.update_stream(document[1].get_contents()[0], b"BT /helv 11 Tf (7) Tj ET [ (")
            document.save(self.folder / "a.pdf")
        status, said = run(str(self.folder / "a.pdf"))
        self.assertEqual((status, said.count("LOOK AT THESE PAGES YOURSELF: 2 ")), (1, 1))

    def test_the_papers_of_the_store(self) -> None:
        (self.folder / "ash-2020").mkdir()
        draw(self.folder / "ash-2020" / "vor.pdf", *POWER)
        with pymupdf.open() as document:
            document.new_page().insert_text((72, 200), "about 104")
            document.save(self.folder / "ash-2020" / "supplement-1.PDF")
        status, said = run("ash-2020")
        self.assertEqual(status, 1)  # the second page of the first has no text
        self.assertIn("ash-2020/supplement-1.PDF: none found in the text of 1 of 1 pages\n", said)
        self.assertIn("vor.pdf: 1 found in the text of 1 of 2 pages\n", said)
        self.assertIn("\n  PDF page 1: about 10^4\n", said)
        self.assertEqual(said.count("FOR THE ASSESSOR"), 1)
        self.assertEqual(said.count("LOOK AT THESE PAGES YOURSELF: 2 "), 1)
        self.assertIn("doesn't rule them out", said)
        self.assertEqual(run(str(self.folder / "ash-2020" / "supplement-1.PDF"))[0], 0)

    def test_files_that_can_not_be_read(self) -> None:
        """They are said to be, and don't stop the others."""
        broken, empty = self.folder / "broken.pdf", self.folder / "empty.pdf"
        broken.write_bytes(b"%PDF-1.4 no more than this")
        parts = (b"<</Type/Catalog/Pages 2 0 R>>", b"<</Type/Pages/Kids[]/Count 0>>")
        parts = b"".join(b"%d 0 obj%sendobj\n" % (n, part) for n, part in enumerate(parts, 1))
        empty.write_bytes(b"%PDF-1.4\n" + parts + b"trailer<</Root 1 0 R>>")
        sound = draw(self.folder / "sound.pdf", *POWER, blank=False)
        self.assertEqual(run(str(sound))[0], 0)
        for name in ("no-such-paper", str(broken), str(empty)):
            status, said = run(name, str(sound))
            self.assertEqual((status, said.count("NOT CHECKED")), (1, 1), name)
            self.assertIn("1 found in the text of 1 of 1 pages\n  PDF page 1: about 10^4", said)
        self.assertEqual(run()[0], 2)

    @unittest.skipUnless((STORE / "connor-et-al-2013").is_dir(), "no corpus store here")
    def test_two_papers_that_have_them(self) -> None:
        """In the second, the minus and the digits of the power are separate pieces of text."""
        found = script.look_at(STORE / "connor-et-al-2013" / "vor.pdf")[0]
        self.assertEqual([page for page, _ in found], [10, 10, 10, 13, 13])
        self.assertTrue(found[0][1].endswith("0.15×10^-6") and found[-1][1].endswith("~10^4–10^5"))
        ((page, text),) = script.look_at(STORE / "marwick-2025" / "vor.pdf")[0]
        self.assertTrue(page == 3 and text.endswith("2.67 × 10^−06"))
        self.assertIn("none found in the text of 1 of 16 pages", run("ross-et-al-2009")[1])
        self.assertEqual(run("ross-2005")[0], 0)  # MuPDF remarks on a font


if __name__ == "__main__":
    unittest.main()
