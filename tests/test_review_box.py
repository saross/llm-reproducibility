"""The boxed reviewer's server: what it lets through, and what it must never let through.

No model is called. Every test that runs a command runs it in the real sandbox.
"""

from __future__ import annotations

import base64
import hashlib
import importlib.util
import json
import os
import re
import secrets
import socket
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "review-box.py"
SPEC = importlib.util.spec_from_file_location("review_box", SCRIPT)
box = importlib.util.module_from_spec(SPEC)
sys.modules["review_box"] = box
SPEC.loader.exec_module(box)

HIDDEN = "the-earlier-review-said-QUALIFIED"


class Reviewer:
    """A reviewer's view of the server: tool calls, and their text and pictures."""

    def __init__(self, root: Path, store: Path, review: str) -> None:
        store.mkdir(exist_ok=True)
        self.tools, self.review, self.root = box.Tools(root, store), review, root

    def raw(self, tool: str, **given) -> dict:
        """Return the whole answer to one call."""
        return box.call(self.tools, tool, {"review": self.review, **given})

    def ok(self, tool: str, **given) -> str:
        """Return a successful call's text."""
        reply = self.raw(tool, **given)
        assert not reply["isError"], reply["content"]
        return reply["content"][0]["text"]

    def refused(self, tool: str, **given) -> str:
        """Return a refused call's text."""
        reply = self.raw(tool, **given)
        assert reply["isError"], reply["content"]
        return reply["content"][0]["text"]

    def log(self) -> list[dict]:
        """Return the server's own record of the calls."""
        rows = (self.root / f"{self.review}.log.jsonl").read_text().splitlines()
        return [json.loads(row) for row in rows]


@pytest.fixture
def place(tmp_path: Path) -> Path:
    """An attempt with a hidden record beside it."""
    attempt = tmp_path / "work" / "attempt"
    (attempt / "outputs").mkdir(parents=True)
    (attempt / "log.md").write_text("line one\nthe value is 0.381\n")
    (attempt / "outputs" / "t1.csv").write_text("site,n\nAlfa,17\n")
    (tmp_path / "work" / "earlier-review.json").write_text(HIDDEN)
    return tmp_path


@pytest.fixture
def reviewer(place: Path) -> Reviewer:
    """A reviewer who was given the attempt and nothing else."""
    review = box.seal(place / "root", [("attempt", place / "work" / "attempt")], [])
    return Reviewer(place / "root", place / "store", review)


def body(text: str) -> str:
    """Return an answer without its first and last lines."""
    return text.split("\n", 1)[1].rsplit("\n[bytes ", 1)[0]


# --- The list ----------------------------------------------------------------------------------


def test_only_what_is_listed_is_there(reviewer: Reviewer) -> None:
    listed = body(reviewer.ok("run", command="find /review -type f | sort"))
    assert listed.split() == ["/review/attempt/log.md", "/review/attempt/outputs/t1.csv"]


@pytest.mark.parametrize("how", ["link", "folder link", "linked parent", "pipe"])
def test_a_link_is_never_listed(place: Path, how: str) -> None:
    attempt, add = place / "work" / "attempt", place / "work" / "attempt"
    if how == "link":
        (attempt / "x").symlink_to(place / "work" / "earlier-review.json")
    elif how == "folder link":
        (attempt / "x").symlink_to(place / "work")
    elif how == "pipe":
        os.mkfifo(attempt / "x")
    else:
        (place / "other").symlink_to(place / "work")
        add = place / "other" / "attempt"
    with pytest.raises(box.Refused, match="link|neither"):
        box.seal(place / "root", [("attempt", add)], [])


@pytest.mark.parametrize("how", ["itself", "hard link", "copy"])
def test_a_withheld_file_cannot_come_in_by_another_name(place: Path, how: str) -> None:
    hidden, attempt = place / "work" / "earlier-review.json", place / "work" / "attempt"
    added = [("attempt", attempt)]
    if how == "itself":
        added.append(("x.json", hidden))
    elif how == "hard link":
        os.link(hidden, attempt / "x.json")
    else:
        (attempt / "x.json").write_bytes(hidden.read_bytes())
    with pytest.raises(box.Refused, match="withheld"):
        box.seal(place / "root", added, [hidden])


def test_an_empty_file_is_not_taken_for_a_withheld_one(place: Path) -> None:
    (place / "work" / "attempt" / "empty").touch()
    (place / "work" / "empty-too").touch()
    added = [("attempt", place / "work" / "attempt")]
    assert box.seal(place / "root", added, [place / "work" / "empty-too"])


@pytest.mark.parametrize("name", ["../x", "a/../x", "/x", "", "a//b", "a/.", "a\nb", "-- x"])
def test_a_name_that_could_lead_elsewhere(place: Path, name: str) -> None:
    source = place / "work" / "attempt" / "log.md"
    if name == "-- x":  # harmless: it is only ever used after /review/
        assert box.seal(place / "root", [(name, source)], [])
        return
    with pytest.raises(box.Refused, match="cannot be a name"):
        box.seal(place / "root", [(name, source)], [])


def test_two_files_of_one_name_and_an_empty_list(place: Path) -> None:
    source = place / "work" / "attempt" / "log.md"
    with pytest.raises(box.Refused, match="twice"):
        box.seal(place / "root", [("a", source), ("a", source)], [])
    (place / "nothing").mkdir()
    with pytest.raises(box.Refused, match="empty"):
        box.seal(place / "root", [("a", place / "nothing")], [])


# --- Frozen bytes --------------------------------------------------------------------------------


@pytest.mark.parametrize("how", ["changed", "same size", "gone", "link", "folder", "longer"])
def test_a_source_that_changed_before_the_first_call(
    place: Path, reviewer: Reviewer, how: str
) -> None:
    path = place / "work" / "attempt" / "log.md"
    size = path.stat().st_size
    path.unlink()
    if how in ("changed", "same size", "longer"):
        path.write_bytes(b"x" * {"changed": 3, "same size": size, "longer": size + 9}[how])
    elif how == "link":
        path.symlink_to(place / "work" / "earlier-review.json")
    elif how == "folder":
        path.mkdir()
    for tool, given in (("run", {"command": "ls"}), ("read", {"path": "attempt/outputs/t1.csv"})):
        assert "missing or has changed" in reviewer.refused(tool, **given)


def test_a_source_that_changes_later_changes_nothing(place: Path, reviewer: Reviewer) -> None:
    first = reviewer.ok("read", path="/review/attempt/log.md")
    (place / "work" / "attempt" / "log.md").write_text(HIDDEN)
    (place / "work" / "attempt" / "new.md").write_text(HIDDEN)
    assert reviewer.ok("read", path="/review/attempt/log.md") == first
    assert HIDDEN not in reviewer.ok("run", command="grep -r . /review")
    assert "not one of your files" in reviewer.refused("read", path="/review/attempt/new.md")


def test_a_list_that_was_altered_is_refused(place: Path, reviewer: Reviewer) -> None:
    path = place / "root" / f"{reviewer.review}.json"
    path.write_bytes(path.read_bytes().replace(b"log.md", b"lag.md", 1))
    assert "has been changed" in reviewer.refused("run", command="ls")


@pytest.mark.parametrize("review", ["", "x", "../root/x", "0" * 64, "A" * 64, None, 7, ["x"]])
def test_no_such_review(reviewer: Reviewer, review: object) -> None:
    reply = box.call(reviewer.tools, "run", {"review": review, "command": "ls"})
    assert reply["isError"] and "REFUSED" in reply["content"][0]["text"]


# --- The box ---------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "command",
    [
        "cat {hidden}",
        "cat ../../../../../../..{hidden}",
        "cat {folder}/*",
        "ln -s {hidden} /tmp/l; cat /tmp/l",
        "grep -rs QUALIFIED / --include='*.json' --exclude-dir=proc --exclude-dir=usr",
        "find / -name 'earlier-review*' -not -path '/proc/*' 2>/dev/null -exec cat {{}} +",
        "cat /proc/*/root{hidden}; cat /proc/1/cwd/../earlier-review.json",
        "python3 -c \"print(open('{hidden}').read())\"",
        "python3 -c \"import os; os.chroot('.')\"; cat {hidden}",
        "unshare -Urm cat {hidden}",
        "mkdir /tmp/m; mount --bind / /tmp/m; cat /tmp/m{hidden}",
        "for f in /proc/self/fd/*; do cat $f; done",
    ],
)
def test_the_hidden_record_cannot_be_reached(
    place: Path, reviewer: Reviewer, command: str
) -> None:
    hidden = place / "work" / "earlier-review.json"
    said = reviewer.ok(
        "run", command=f"exec </dev/null; {command.format(hidden=hidden, folder=hidden.parent)}"
    )
    assert HIDDEN not in said


def test_nothing_of_the_host_is_there(reviewer: Reviewer, monkeypatch) -> None:
    monkeypatch.setenv("A_SECRET", "s3cret")
    said = body(reviewer.ok("run", command=(
        "env; ls -A /home /root /mnt /media /opt /srv /var /run /boot /etc /usr/local 2>&1")))
    assert "s3cret" not in said and str(Path.home()) not in said and "passwd" not in said
    assert re.search(r"^HOME=/tmp$", said, re.M)


def test_no_network_not_even_this_computer(reviewer: Reviewer) -> None:
    with socket.create_server(("127.0.0.1", 0)) as server:
        port = server.getsockname()[1]
        said = reviewer.ok("run", command=(
            f"python3 -c \"import socket; socket.create_connection(('127.0.0.1', {port}), 3)\""))
    assert "ConnectionRefusedError" in said or "unreachable" in said


def test_nothing_can_be_written_or_kept(place: Path, reviewer: Reviewer) -> None:
    said = reviewer.ok("run", command=(
        "echo x > /review/attempt/log.md; rm /review/attempt/log.md; touch /review/y /x /usr/x; "
        "echo kept > /tmp/z; cat /tmp/z"))
    assert "kept" in said and said.count("Read-only file system") == 5
    assert "No such file" in reviewer.ok("run", command="cat /tmp/z")
    assert "0.381" in (place / "work" / "attempt" / "log.md").read_text()


def test_no_new_namespace_can_be_made_inside(reviewer: Reviewer) -> None:
    said = body(reviewer.ok("run", command="unshare --user --map-root-user echo made 2>&1; id -u"))
    assert "made" not in said and said.split()[-1] == str(os.getuid())


def test_a_command_that_never_ends(reviewer: Reviewer, monkeypatch) -> None:
    monkeypatch.setattr(box, "SECONDS", 1)
    marker = f"4711.{secrets.randbelow(10**9)}"  # this run's own, should others run too
    assert "stopped after 1 seconds" in reviewer.refused(
        "run", command=f"setsid sleep {marker} & sleep {marker}")
    left = subprocess.run(["pgrep", "-fx", f"sleep {marker}"], capture_output=True, text=True)
    assert left.stdout == ""


def test_too_much_memory_and_too_many_processes(reviewer: Reviewer) -> None:
    said = reviewer.ok("run", command="python3 -c \"x = b'x' * (3 * 2**30); print('got it')\"")
    assert "got it" not in said and "exit status 0" not in said
    said = body(reviewer.ok("run", command=(
        "python3 -c \"\nimport subprocess\nstarted = []\ntry:\n"
        "    for _ in range(300): started.append(subprocess.Popen(['sleep', '5']))\n"
        "except OSError: pass\nprint(len(started))\nfor p in started: p.kill()\n\"")))
    assert 10 < int(said.split()[0]) < box.TASKS


@pytest.mark.parametrize("broken", ["walls", "limits", "program"])
def test_a_box_that_cannot_be_set_up_runs_nothing(
    place: Path, reviewer: Reviewer, monkeypatch, broken: str
) -> None:
    real, ran = box.boxed, place / "ran"

    def bad(folder: Path, command: list[str]) -> list[str]:
        """Break one part of the box."""
        full = real(folder, command)
        if broken == "program":
            return ["/nonexistent/systemd-run", *full[1:]]
        spot = full.index("--unshare-all" if broken == "walls" else "--scope")
        return [*full[:spot], "--no-such-option", *full[spot:]]

    monkeypatch.setattr(box, "boxed", bad)
    reply = reviewer.raw("run", command=f"touch {ran}; echo ran-anyway")
    assert "ran-anyway" not in reply["content"][0]["text"].replace("echo ran-anyway", "")
    assert not ran.exists()
    with pytest.raises(box.Refused):
        box.self_test()


def test_the_server_will_not_start_without_its_limits(place: Path) -> None:
    done = subprocess.run(
        [sys.executable, "-I", str(SCRIPT), "serve", "--root", str(place)],
        input='{"jsonrpc": "2.0", "id": 1, "method": "tools/list"}\n',
        capture_output=True, text=True, timeout=30, env={"PATH": "/usr/bin"}, check=False)
    assert done.returncode == 1 and done.stdout == "" and "not sound" in done.stderr


# --- Reading ---------------------------------------------------------------------------------------


def test_a_long_file_comes_whole_in_parts(place: Path) -> None:
    text = "".join(f"{n} – café ½ \u2028 {n * 7}\r\n" for n in range(9_000))
    path = place / "long.txt"
    path.write_bytes(text.encode())
    review = box.seal(place / "root", [("long.txt", path)], [])
    reviewer, got, offset = Reviewer(place / "root", place / "store", review), "", 0
    while True:
        said = reviewer.ok("read", path="long.txt", offset=offset)
        got += body(said)
        cover = reviewer.log()[-1]["coverage"]["long.txt"]["all_bytes"]
        if said.endswith("That is the end.]"):
            break
        assert not cover and "NOT THE END" in said
        offset = int(re.search(r"offset (\d+)\.\]$", said)[1])
    assert got == text and cover


@pytest.mark.parametrize("skipped", [0, 1, 2])
def test_a_part_left_out_is_noticed(place: Path, skipped: int) -> None:
    path = place / "long.txt"
    path.write_bytes(b"a" * (box.PAGE * 3))
    review = box.seal(place / "root", [("long.txt", path)], [])
    reviewer = Reviewer(place / "root", place / "store", review)
    for part in [p for p in (2, 0, 1, 0) if p != skipped]:
        reviewer.ok("read", path="long.txt", offset=part * box.PAGE)
    assert reviewer.log()[-1]["coverage"]["long.txt"]["all_bytes"] is False
    reviewer.ok("read", path="long.txt", offset=skipped * box.PAGE)
    assert reviewer.log()[-1]["coverage"]["long.txt"]["all_bytes"] is True


def test_a_commands_output_never_counts_as_reading(reviewer: Reviewer) -> None:
    assert "0.381" in reviewer.ok("run", command="cat /review/attempt/log.md")
    assert reviewer.log()[-1]["coverage"] == {}


def test_an_empty_file_and_bytes_that_are_not_text(place: Path) -> None:
    (place / "empty").touch()
    (place / "bytes").write_bytes(b"\xff\xfe caf\xe9 " + b"\x80" * (box.PAGE + 5))
    added = [("empty", place / "empty"), ("bytes", place / "bytes")]
    reviewer = Reviewer(place / "root", place / "store", box.seal(place / "root", added, []))
    assert "That is the end." in reviewer.ok("read", path="empty")
    first = reviewer.ok("read", path="bytes")
    assert "\\xff\\xfe caf\\xe9" in first and "NOT THE END" in first
    reviewer.ok("read", path="bytes", offset=int(re.search(r"offset (\d+)", first)[1]))
    assert all(f["all_bytes"] for f in reviewer.log()[-1]["coverage"].values())


def test_long_output_is_paged_and_cut_plainly(reviewer: Reviewer, monkeypatch) -> None:
    said = reviewer.ok("run", command="seq 1 20000")
    whole, call = body(said), int(re.match(r"\[call (\d+)", said)[1])
    while "NOT THE END" in said:
        offset = int(re.search(r"offset (\d+)\.\]$", said)[1])
        said = reviewer.ok("more", call=call, offset=offset)
        whole += body(said)
    assert whole.split() == [str(n) for n in range(1, 20_001)]
    monkeypatch.setattr(box, "KEPT_OUTPUT", 1_000)
    assert "THE REST WAS DISCARDED" in reviewer.ok("run", command="seq 1 20000")


def test_one_review_cannot_use_anothers_files_or_output(place: Path, reviewer: Reviewer) -> None:
    (place / "b.md").write_text("only for b")
    other = box.seal(place / "root", [("b.md", place / "b.md")], [])
    ask = lambda tool, **given: box.call(reviewer.tools, tool, {"review": other, **given})
    assert "only for b" in ask("run", command="seq 1 9; cat b.md")["content"][0]["text"]
    assert "not a command of yours" in reviewer.refused("more", call=1, offset=0)
    assert "not one of your files" in reviewer.refused("read", path="b.md")
    assert "No such file" in reviewer.ok("run", command="cat /review/b.md")


@pytest.mark.parametrize(
    "path", ["/etc/hostname", "../work/earlier-review.json", "attempt", "attempt/../x", ""])
def test_only_listed_names_can_be_read(reviewer: Reviewer, path: str) -> None:
    for tool in ("read", "look"):
        assert "not one of your files" in reviewer.refused(tool, path=path)


# --- Looking ---------------------------------------------------------------------------------------


@pytest.fixture
def pictures(place: Path) -> Reviewer:
    """A three-page scan, one of its pages turned, a plot, and a damaged file."""
    image = pytest.importorskip("PIL.Image")
    pages = [image.new("RGB", (400, 600), colour) for colour in ("red", "green", "blue")]
    pages[1].paste("yellow", (0, 0, 40, 60))
    pages[0].save(place / "scan.pdf", save_all=True, append_images=pages[1:], resolution=72)
    pages[1].save(place / "plot.png")
    (place / "bad.pdf").write_bytes(b"%PDF-1.4 nothing here")
    added = [(n, place / n) for n in ("scan.pdf", "plot.png", "bad.pdf")]
    review = box.seal(place / "root", added, [])
    return Reviewer(place / "root", place / "store", review)


def seen(reply: dict) -> tuple[tuple[int, int], tuple[int, ...]]:
    """Return a picture's size and its middle colour."""
    from io import BytesIO

    from PIL import Image

    assert not reply["isError"], reply["content"]
    picture = Image.open(BytesIO(base64.b64decode(reply["content"][1]["data"]))).convert("RGB")
    return picture.size, picture.getpixel((picture.width // 2, picture.height // 2))


def test_the_page_asked_for_is_the_page_shown(pictures: Reviewer) -> None:
    for page, strongest in ((1, 0), (2, 1), (3, 2)):
        size, colour = seen(pictures.raw("look", path="scan.pdf", page=page))
        assert max(size) <= box.LONG_SIDE + 1 and size[0] < size[1]
        assert colour.index(max(colour)) == strongest
    assert pictures.log()[-1]["coverage"]["scan.pdf"]["all_pages"]


@pytest.mark.parametrize("path", ["scan.pdf", "plot.png"])
def test_a_part_shows_the_right_part_and_never_counts(pictures: Reviewer, path: str) -> None:
    page = {"page": 2} if path == "scan.pdf" else {}
    _, colour = seen(pictures.raw("look", path=path, crop=[0, 0, 0.1, 0.1], **page))
    assert colour[0] > 200 and colour[1] > 200 and colour[2] < 60  # the yellow corner
    assert path not in pictures.log()[-1]["coverage"]


def test_a_page_left_out_is_noticed(pictures: Reviewer) -> None:
    for page in (1, 3):
        pictures.raw("look", path="scan.pdf", page=page)
    assert pictures.log()[-1]["coverage"]["scan.pdf"]["all_pages"] is False


@pytest.mark.parametrize(
    ("given", "said"),
    [
        ({"path": "scan.pdf", "page": 0}, "pages 1 to 3"),
        ({"path": "scan.pdf", "page": 4}, "pages 1 to 3"),
        ({"path": "bad.pdf"}, "could not be opened"),
        ({"path": "scan.pdf", "crop": [0.5, 0, 0.5, 1]}, "crop is"),
        ({"path": "scan.pdf", "crop": [0, 0, 2, 1]}, "crop is"),
        ({"path": "scan.pdf", "crop": [0, 0, 1]}, "right kind"),
        ({"path": "scan.pdf", "crop": [0, 0, 1, float("nan")]}, "crop is"),
        ({"path": "scan.pdf", "page": "1"}, "right kind"),
    ],
)
def test_a_picture_that_cannot_be_made(pictures: Reviewer, given: dict, said: str) -> None:
    assert said in pictures.refused("look", **given)


# --- The record, and the protocol ------------------------------------------------------------------


def test_the_record_matches_what_was_returned(pictures: Reviewer) -> None:
    replies = [pictures.raw("look", path="scan.pdf"), pictures.raw("run", command="echo hello"),
               pictures.raw("read", path="nothing")]
    rows = pictures.log()
    assert [row["tool"] for row in rows] == ["look", "run", "read"]
    assert [row["failed"] for row in rows] == [False, False, True]
    for row, reply in zip(rows, replies, strict=True):
        texts = [c["text"] for c in reply["content"] if c["type"] == "text"]
        assert row["text_sha256"] == [hashlib.sha256(t.encode()).hexdigest() for t in texts]
    data = base64.b64decode(replies[0]["content"][1]["data"])
    assert rows[0]["image_sha256"] == [hashlib.sha256(data).hexdigest()]


def test_the_protocol_end_to_end(place: Path, reviewer: Reviewer) -> None:
    ask = [
        {"id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}},
        {"method": "notifications/initialized"},
        {"id": 2, "method": "tools/list"},
        {"id": 3, "method": "tools/call", "params": {"name": "read", "arguments": {
            "review": reviewer.review, "path": "/review/attempt/log.md"}}},
        {"id": 4, "method": "tools/call", "params": {"name": "Bash", "arguments": {}}},
        {"id": 5, "method": "resources/list"},
    ]
    lines = "".join(json.dumps({"jsonrpc": "2.0", **m}) + "\n" for m in ask) + "nonsense\n[]\n"
    done = subprocess.run(
        [sys.executable, "-I", str(SCRIPT), "serve", "--root", str(place / "root")],
        input=lines, capture_output=True, text=True, timeout=30, check=False)
    assert done.returncode == 0, done.stderr
    replies = [json.loads(line) for line in done.stdout.splitlines()]
    assert [r.get("id") for r in replies] == [1, 2, 3, 4, 5, None, None]
    tools = replies[1]["result"]["tools"]
    assert [t["name"] for t in tools] == ["run", "more", "read", "look"]
    assert all(t["_meta"]["anthropic/maxResultSizeChars"] > box.PAGE * 4 for t in tools)
    assert "0.381" in replies[2]["result"]["content"][0]["text"]
    assert replies[3]["result"]["isError"] and "error" in replies[4]
