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
import select
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "review-box.py"
SPEC = importlib.util.spec_from_file_location("review_box", SCRIPT)
box = importlib.util.module_from_spec(SPEC)
sys.modules["review_box"] = box
SPEC.loader.exec_module(box)

AUDIT = importlib.util.spec_from_file_location(
    "review_box_audit_for_the_server", SCRIPT.with_name("review-box-audit.py"))
audit = importlib.util.module_from_spec(AUDIT)
AUDIT.loader.exec_module(audit)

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

    def rows(self) -> list[dict]:
        """Return the server's own record, its first row included."""
        rows = (self.root / f"{self.review}.log.jsonl").read_text().splitlines()
        return [json.loads(row) for row in rows]

    def log(self) -> list[dict]:
        """Return the server's own record of the calls."""
        return [row for row in self.rows() if "opened" not in row]

    def gave(self) -> dict:
        """Return the facts that the last row states."""
        return self.log()[-1]["gave"]

    def whole(self, name: str) -> bool:
        """Say whether the facts of all the rows add up to the whole file, as the audit does."""
        entry = json.loads((self.root / f"{self.review}.json").read_text())["files"][name]
        return audit.read_in_full(name, entry, [row["gave"] for row in self.log()])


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


# --- The list ------------------------------------------------------------------------------------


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
    with pytest.raises(box.Refused, match="a link$|neither a file"):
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


@pytest.mark.parametrize(
    "name", ["../x", "a/../x", "/x", "", "a//b", "a/.", "a\nb", "a\udce9b"])
def test_a_name_that_could_lead_elsewhere(place: Path, name: str) -> None:
    source = place / "work" / "attempt" / "log.md"
    with pytest.raises(box.Refused, match="cannot be a name"):
        box.seal(place / "root", [(name, source)], [])


@pytest.mark.parametrize(
    "name", ["-- x", "Płonka [2003] 'fig' #1; 50%~!.csv", "a  b", "–rf", "$(id)"])
def test_an_odd_name_is_only_a_name(place: Path, name: str) -> None:
    review = box.seal(place / "root", [(name, place / "work" / "attempt" / "log.md")], [])
    reviewer = Reviewer(place / "root", place / "store", review)
    assert "0.381" in reviewer.ok("read", path=f"/review/{name}")


def test_a_folder_that_cannot_be_opened_or_is_empty(place: Path) -> None:
    hidden = place / "work" / "withheld"
    (hidden / "inner").mkdir(parents=True)
    (hidden / "inner" / "x").write_text(HIDDEN)
    added = [("attempt", place / "work" / "attempt")]
    (hidden / "inner").chmod(0)
    try:
        for args in ((added, [hidden]), ([("h", hidden)], [])):
            with pytest.raises(box.Refused, match="cannot be opened"):
                box.seal(place / "root", *args)
    finally:
        (hidden / "inner").chmod(0o700)
    (place / "work" / "attempt" / "nothing").mkdir()
    with pytest.raises(box.Refused, match="is empty"):
        box.seal(place / "root", added, [])


def test_a_name_that_is_both_a_file_and_a_folder(place: Path) -> None:
    source = place / "work" / "attempt" / "log.md"
    with pytest.raises(box.Refused, match="as a file and as a folder"):
        box.seal(place / "root", [("a", source), ("a/b/c", source)], [])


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


def test_a_review_is_opened_once(place: Path, reviewer: Reviewer) -> None:
    reviewer.ok("read", path="attempt/log.md")
    again = Reviewer(place / "root", place / "store", reviewer.review)
    for _ in range(2):
        assert "opened before" in again.refused("read", path="attempt/log.md")
    assert reviewer.ok("read", path="attempt/log.md")  # the first server still has it
    assert len({row["server"] for row in reviewer.log()}) == 2


def test_a_disk_that_fills_is_said_to_be_that(
    place: Path, reviewer: Reviewer, monkeypatch
) -> None:
    def full(self: Path, data: bytes) -> int:
        """Fail as a full disk does."""
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(Path, "write_bytes", full)
    for _ in range(2):
        assert "No space left" in reviewer.refused("run", command="ls")
    assert list((place / "store").iterdir()) == []


def test_a_refused_review_leaves_no_files_and_stays_refused(
    place: Path, reviewer: Reviewer
) -> None:
    source = place / "work" / "attempt" / "log.md"
    was = source.read_text()
    source.write_text("changed")
    assert "has changed" in reviewer.refused("run", command="ls")
    source.write_text(was)
    assert "has changed" in reviewer.refused("run", command="ls")
    assert list((place / "store").iterdir()) == []
    assert [row["failed"] for row in reviewer.log()] == [True, True]


@pytest.mark.parametrize("review", ["", "x", "../root/x", "0" * 64, "A" * 64, None, 7, ["x"]])
def test_no_such_review(reviewer: Reviewer, review: object) -> None:
    reply = box.call(reviewer.tools, "run", {"review": review, "command": "ls"})
    assert reply["isError"] and "REFUSED" in reply["content"][0]["text"]
    record = reviewer.root / f"server-{reviewer.tools.server}.log.jsonl"
    assert json.loads(record.read_text())["given"]["review"] == review


# --- The box -------------------------------------------------------------------------------------


def test_nothing_of_the_host_is_there(reviewer: Reviewer, monkeypatch) -> None:
    monkeypatch.setenv("A_SECRET", "s3cret")
    said = body(reviewer.ok("run", command=(
        "env; ls -A /home /root /mnt /media /opt /srv /var /run /boot /etc /usr/local 2>&1")))
    assert "s3cret" not in said and Path.home().name not in said and "passwd" not in said
    assert re.search(r"^HOME=/tmp$", said, re.M)


def test_the_servers_own_environment_is_not_in_proc(reviewer: Reviewer, monkeypatch) -> None:
    monkeypatch.setenv("A_SECRET", "s3cret")
    said = body(reviewer.ok("run", command=(
        "cat /proc/[0-9]*/environ | tr '\\0' '\\n' | sort -u")))
    assert "s3cret" not in said and "DBUS" not in said and "XDG" not in said
    assert "HOME=/tmp" in said  # so /proc was there, and was read


KEYS = """python3 -c "
import ctypes
libc = ctypes.CDLL(None, use_errno=True)
for number, args in ((248, (b'user', b'box-test', b'left', 4, -3)), (249, (b'user', b'x', None, 0)),
                     (250, (0, -3, 0)), (425, (1, None))):
    print(number, libc.syscall(number, *args), ctypes.get_errno())
import socket
for family in (40, 16, 17, 38):
    try: socket.socket(family, socket.SOCK_DGRAM); print(family, 'made')
    except OSError as error: print(family, error.errno)
for family in (1, 2, 10): socket.socket(family); print(family, 'made')
" """


@pytest.mark.skipif(box.platform.machine() != "x86_64", reason="the numbers are for x86-64")
def test_the_key_store_and_odd_sockets_are_closed(reviewer: Reviewer) -> None:
    said = body(reviewer.ok("run", command=KEYS)).split("\n")
    assert said[:4] == ["248 -1 1", "249 -1 1", "250 -1 1", "425 -1 1"]
    assert said[4:11] == ["40 1", "16 1", "17 1", "38 1", "1 made", "2 made", "10 made"]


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


@pytest.mark.parametrize(("command", "said"), [
    ("echo keep; echo more >> /dev/stdout; echo end", "keep\nmore\nend\n"),
    ("echo first; echo a warning > /dev/stderr; echo last", "first\na warning\nlast\n"),
    ("echo one; python3 -c \"open('/dev/stdout', 'w').write('two\\\\n')\"; echo three",
     "one\ntwo\nthree\n")])
def test_a_command_may_open_its_output_again(reviewer: Reviewer, command: str, said: str) -> None:
    assert body(reviewer.ok("run", command=command)) == said


def test_the_names_of_the_hosts_keys_are_not_shown(reviewer: Reviewer) -> None:
    said = body(reviewer.ok("run", command="cat /proc/keys /proc/key-users 2>/dev/null; echo end"))
    assert said == "end\n"


def test_a_command_that_never_ends(reviewer: Reviewer, monkeypatch) -> None:
    monkeypatch.setattr(box, "SECONDS", 1)
    marker = f"4711.{secrets.randbelow(10**9)}"  # this run's own, should others run too
    assert "stopped after 1 seconds" in reviewer.refused(
        "run", command=f"setsid sleep {marker} & sleep {marker}")
    left = subprocess.run(["pgrep", "-fx", f"sleep {marker}"], capture_output=True, text=True)
    assert left.stdout == ""


def test_too_much_memory_and_too_many_processes(reviewer: Reviewer, monkeypatch) -> None:
    # This runs out of memory on purpose, and the desktop would tell whoever sits there each time.
    # It does so when the unit fails as a whole, so here alone the unit goes on without the process
    # that was killed. The box itself must not: half a command's output would pass for all of it.
    real = box.boxed
    monkeypatch.setattr(box, "boxed", lambda *given: [
        part for word in real(*given)
        for part in ([word, "-p", "OOMPolicy=continue"] if word == "--scope" else [word])])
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

    def bad(folder: Path, command: list[str], filter_at: int) -> list[str]:
        """Break one part of the box."""
        full = real(folder, command, filter_at)
        if broken == "program":
            return ["/nonexistent/systemd-run", *full[1:]]
        spot = full.index("--unshare-all" if broken == "walls" else "--scope")
        return [*full[:spot], "--no-such-option", *full[spot:]]

    monkeypatch.setattr(box, "boxed", bad)
    said = reviewer.refused("run", command=f"touch {ran}; echo ran-anyway")
    assert "box did not start" in said or "could not be started" in said
    assert not ran.exists() and reviewer.log()[-1]["failed"]
    with pytest.raises(box.Refused):
        box.self_test()


#: One wall taken down at a time: what is changed in the command, and what the self-test must say.
DOWN = {
    "/review is writable": ('"--ro-bind", str(folder), "/review"',
                            '"--bind", str(folder), "/review"'),
    "/ is writable": ('"--remount-ro", "/", ', ""),
    "processes": ('"--unshare-all", "--unshare-user"',
                  '"--unshare-user", "--unshare-net", "--unshare-uts"'),
    "/etc": ('"--ro-bind", "/etc/fonts", "/etc/fonts"', '"--ro-bind", "/etc", "/etc"'),
    "folders": ('"--size", "268435456", "--tmpfs", "/tmp"', '"--ro-bind", "/usr/share", "/tmp"'),
    "/usr/local": ('"--tmpfs", "/usr/local"', '"--ro-bind", "/usr/share", "/usr/local"'),
    "the server's environment": ('"/usr/bin/env", "-i",', ""),
    "environment": ('"--clearenv",', '"--clearenv", "--setenv", "EXTRA", "1",'),
    "network": ('"--unshare-all",', '"--unshare-all", "--share-net",'),
    "namespaces": ('"--disable-userns",', ""),
    "keys": ('"--seccomp", str(filter_at),', ""),
    "limits": ('"-p", f"MemoryMax={MEMORY}", ', ""),
    "limits ": ('"-p", f"TasksMax={TASKS}", ', ""),
    "limits  ": ('"-p", "MemorySwapMax=0",', ""),
    "/": ('"--ro-bind", str(folder), "/review",\n    ]',
          '"--ro-bind", str(folder), "/review", "--ro-bind", "/usr/share", "/data",\n    ]'),
    "/dev": ('"--dev", "/dev",', '"--dev-bind", "/dev", "/dev",'),
    "file's size": ('f"--fsize={FILE_LIMIT}", ', ""),
    "names of keys": ('"--ro-bind", "/dev/null", "/proc/keys",', ""),
    "sockets": ("FAMILIES = (1, 2, 10)", "FAMILIES = (1, 2, 10, 40)"),
    "service's home": ('        walls += ["--tmpfs", home]', "        pass"),
    "no pictures": ("import PIL.Image, PIL.ImageOps", "import PIL.NoSuchThing"),
}


@pytest.mark.parametrize("wall", DOWN)
def test_the_self_test_notices_each_wall_that_is_down(place: Path, wall: str) -> None:
    if wall == "service's home" and not any(map(os.listdir, box.homes())):
        pytest.skip("no service keeps anything in a home under /usr here")
    was, now = DOWN[wall]
    source = SCRIPT.read_text()
    assert source.count(was) == 1
    broken = place / "broken.py"
    broken.write_text(source.replace(was, now))
    done = subprocess.run([sys.executable, "-I", str(broken), "serve", "--root", str(place)],
                          input="", capture_output=True, text=True, timeout=30, check=False)
    assert done.returncode == 1 and "not sound" in done.stderr and wall.strip() in done.stderr


def test_the_server_will_not_start_without_its_limits(place: Path) -> None:
    done = subprocess.run(
        [sys.executable, "-I", str(SCRIPT), "serve", "--root", str(place)],
        input='{"jsonrpc": "2.0", "id": 1, "method": "tools/list"}\n',
        capture_output=True, text=True, timeout=30, env={"PATH": "/usr/bin"}, check=False)
    assert done.returncode == 1 and done.stdout == "" and "not sound" in done.stderr


# --- Reading -------------------------------------------------------------------------------------


def test_a_long_file_comes_whole_in_parts(place: Path) -> None:
    text = "".join(f"{n} – café ½ \u2028 {n * 7}\r\n" for n in range(9_000))
    path = place / "long.txt"
    path.write_bytes(text.encode())
    review = box.seal(place / "root", [("long.txt", path)], [])
    reviewer, got, offset = Reviewer(place / "root", place / "store", review), "", 0
    while True:
        said = reviewer.ok("read", path="long.txt", offset=offset)
        got += body(said)
        cover = reviewer.whole("long.txt")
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
    assert not reviewer.whole("long.txt")
    reviewer.ok("read", path="long.txt", offset=skipped * box.PAGE)
    assert reviewer.whole("long.txt")


def test_a_commands_output_never_counts_as_reading(reviewer: Reviewer) -> None:
    assert "0.381" in reviewer.ok("run", command="cat /review/attempt/log.md")
    assert reviewer.gave() == {}


def test_an_empty_file_and_bytes_that_are_not_text(place: Path) -> None:
    (place / "empty").touch()
    (place / "bytes").write_bytes(b"\xff\xfe caf\xe9 " + b"\x80" * (box.PAGE + 5))
    added = [("empty", place / "empty"), ("bytes", place / "bytes")]
    reviewer = Reviewer(place / "root", place / "store", box.seal(place / "root", added, []))
    assert "That is the end." in reviewer.ok("read", path="empty")
    first = reviewer.ok("read", path="bytes")
    assert "\\xff\\xfe caf\\xe9" in first and "NOT THE END" in first
    reviewer.ok("read", path="bytes", offset=int(re.search(r"offset (\d+)", first)[1]))
    assert "NOT A TEXT FILE" in first and "NOT A TEXT" not in reviewer.ok("read", path="empty")
    assert reviewer.whole("empty") and not reviewer.whole("bytes")


def test_long_output_is_paged_and_cut_plainly(reviewer: Reviewer, monkeypatch) -> None:
    said = reviewer.ok("run", command="seq 1 20000")
    whole, call = body(said), int(re.match(r"\[call (\d+)", said)[1])
    while "NOT THE END" in said:
        offset = int(re.search(r"offset (\d+)\.\]$", said)[1])
        said = reviewer.ok("more", call=call, offset=offset)
        whole += body(said)
    assert whole.split() == [str(n) for n in range(1, 20_001)]
    monkeypatch.setattr(box, "KEPT_OUTPUT", 1_000)
    assert "STOPPED after 1000 bytes" in reviewer.ok("run", command="seq 1 20000")
    assert "STOPPED after 1000 bytes" in reviewer.ok("run", command="yes")  # and at once


def test_old_output_makes_way_for_new(reviewer: Reviewer, monkeypatch) -> None:
    monkeypatch.setattr(box, "ALL_KEPT", 5_000)
    for _ in range(3):
        reviewer.ok("run", command="head -c 2000 /dev/zero | tr '\\0' x")
    assert "no longer kept" in reviewer.refused("more", call=1, offset=0)
    assert reviewer.ok("more", call=2, offset=0) and reviewer.ok("more", call=3, offset=0)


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


# --- Looking -------------------------------------------------------------------------------------


@pytest.fixture
def pictures(place: Path) -> Reviewer:
    """A three-page scan, a plot, and a damaged file. Page 2 and the plot have a yellow corner."""
    from PIL import Image as image  # needed: without it no picture would be tested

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
    assert pictures.whole("scan.pdf")


@pytest.mark.parametrize("path", ["scan.pdf", "plot.png"])
def test_a_part_shows_the_right_part_and_never_counts(pictures: Reviewer, path: str) -> None:
    page = {"page": 2} if path == "scan.pdf" else {}
    _, colour = seen(pictures.raw("look", path=path, crop=[0, 0, 0.1, 0.1], **page))
    assert colour[0] > 200 and colour[1] > 200 and colour[2] < 60  # the yellow corner
    assert pictures.gave()["whole"] is False and not pictures.whole(path)


def test_clear_deep_and_turned_pictures_are_shown_as_a_viewer_would(place: Path) -> None:
    from PIL import Image, ImageDraw

    clear = Image.new("RGBA", (300, 100), (0, 0, 0, 0))
    ImageDraw.Draw(clear).rectangle((0, 0, 30, 100), fill=(0, 0, 0, 255))
    clear.save(place / "clear.png")
    clear.quantize(8).save(place / "palette.png")
    deep = Image.new("I;16", (300, 100), 32_896)
    deep.save(place / "deep.png")
    turned = Image.new("RGB", (300, 100), "red")
    turned.paste("blue", (0, 0, 150, 100))
    tag = Image.Exif()
    tag[0x0112] = 6  # to be shown a quarter turn clockwise, so that its left side is at the top
    turned.save(place / "turned.jpg", exif=tag)
    frames = [Image.new("P", (50, 50), n) for n in (1, 2)]
    frames[0].save(place / "two.png", save_all=True, append_images=frames[1:])
    names = ("clear.png", "palette.png", "deep.png", "turned.jpg", "two.png")
    review = box.seal(place / "root", [(n, place / n) for n in names], [])
    reviewer = Reviewer(place / "root", place / "store", review)
    for name in ("clear.png", "palette.png"):
        _, middle = seen(reviewer.raw("look", path=name))
        _, edge = seen(reviewer.raw("look", path=name, crop=[0, 0, 0.09, 1]))
        assert min(middle) > 250 and max(edge) < 5, name
    assert all(120 < c < 136 for c in seen(reviewer.raw("look", path="deep.png"))[1])
    size, _ = seen(reviewer.raw("look", path="turned.jpg"))
    _, top = seen(reviewer.raw("look", path="turned.jpg", crop=[0, 0, 1, 0.4]))
    assert size[0] < size[1] and top[2] > 200 and top[0] < 60
    assert "several pictures" in reviewer.refused("look", path="two.png")
    assert reviewer.gave() == {}


def pdf(*objects: str) -> bytes:
    """Return a small PDF; `pdftoppm` finds the objects without a table of them."""
    parts = [f"{n} 0 obj{o}endobj\n" for n, o in enumerate(objects, 1)]
    return ("%PDF-1.4\n" + "".join(parts) + "trailer<</Root 1 0 R/Info 4 0 R>>\n").encode()


ROOT_AND_PAGES = ("<</Type/Catalog/Pages 2 0 R>>", "<</Type/Pages/Kids[3 0 R]/Count 1>>")


def test_a_page_with_a_crop_box_is_shown_whole(place: Path) -> None:
    drawing = "1 0 0 rg 150 150 500 700 re f"  # red, exactly the crop box
    (place / "crop.pdf").write_bytes(pdf(
        *ROOT_AND_PAGES,
        "<</Type/Page/Parent 2 0 R/MediaBox[0 0 800 1000]/CropBox[150 150 650 850]"
        "/Contents 5 0 R>>",
        "<<>>", f"<</Length {len(drawing)}>>stream\n{drawing}\nendstream "))
    review = box.seal(place / "root", [("crop.pdf", place / "crop.pdf")], [])
    reviewer = Reviewer(place / "root", place / "store", review)
    for crop in ([0, 0, 0.1, 0.1], [0.9, 0.9, 1, 1]):
        _, colour = seen(reviewer.raw("look", path="crop.pdf", crop=crop))
        assert colour[0] > 200 and colour[1] < 60


@pytest.mark.parametrize("real", ["200 100", "1000000 100"])
def test_a_title_cannot_pass_for_a_page_size(place: Path, real: str) -> None:
    """Such a file is refused, since nothing says which of the lines is the real one."""
    title = r"x\nPages:           1\nPage    1 size:      60 x 80 pts\nPage    1 rot:       0\n"
    (place / "forged.pdf").write_bytes(pdf(
        *ROOT_AND_PAGES, f"<</Type/Page/Parent 2 0 R/MediaBox[0 0 {real}]>>",
        f"<</Title({title})>>"))
    review = box.seal(place / "root", [("forged.pdf", place / "forged.pdf")], [])
    reviewer = Reviewer(place / "root", place / "store", review)
    assert "could not be opened" in reviewer.refused("look", path="forged.pdf")
    assert reviewer.gave() == {}


@pytest.mark.parametrize("line", ["Page    2 size:  60 x 80 pts", "Page 1 size: odd"])
def test_a_title_cannot_add_a_page(place: Path, line: str) -> None:
    (place / "forged.pdf").write_bytes(pdf(
        *ROOT_AND_PAGES, "<</Type/Page/Parent 2 0 R/MediaBox[0 0 200 100]>>",
        rf"<</Title(x\n{line}\n)>>"))
    review = box.seal(place / "root", [("forged.pdf", place / "forged.pdf")], [])
    reviewer = Reviewer(place / "root", place / "store", review)
    assert "one size for each" in reviewer.refused("look", path="forged.pdf")


@pytest.mark.parametrize(("size", "counts"), [("595 842", True), ("2380 3368", False),
                                              ("1000000 100", False)])
def test_a_page_too_small_to_read_does_not_count(place: Path, size: str, counts: bool) -> None:
    (place / "p.pdf").write_bytes(pdf(
        *ROOT_AND_PAGES, f"<</Type/Page/Parent 2 0 R/MediaBox[0 0 {size}]>>", "<<>>"))
    review = box.seal(place / "root", [("p.pdf", place / "p.pdf")], [])
    reviewer = Reviewer(place / "root", place / "store", review)
    said = reviewer.ok("look", path="p.pdf")
    assert ("whole page" in said) is counts and ("TOO SMALL" in said) is not counts
    assert reviewer.gave()["large_enough"] is counts and reviewer.whole("p.pdf") is counts


def test_a_page_that_cannot_be_drawn_fully_says_so(place: Path) -> None:
    drawing = "/Missing Do"
    (place / "broken.pdf").write_bytes(pdf(
        *ROOT_AND_PAGES, "<</Type/Page/Parent 2 0 R/MediaBox[0 0 200 100]/Contents 5 0 R>>",
        "<<>>", f"<</Length {len(drawing)}>>stream\n{drawing}\nendstream "))
    review = box.seal(place / "root", [("broken.pdf", place / "broken.pdf")], [])
    reviewer = Reviewer(place / "root", place / "store", review)
    assert "DRAWN WITH ERRORS" in reviewer.ok("look", path="broken.pdf")
    assert reviewer.gave()["complaint"] and reviewer.whole("broken.pdf")


def test_a_page_left_out_is_noticed(pictures: Reviewer) -> None:
    for page in (1, 3):
        pictures.raw("look", path="scan.pdf", page=page)
    assert not pictures.whole("scan.pdf")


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


# --- The record, and the protocol ----------------------------------------------------------------


def test_the_record_matches_what_was_returned(pictures: Reviewer) -> None:
    replies = [pictures.raw("look", path="scan.pdf"), pictures.raw("run", command="echo hello"),
               pictures.raw("read", path="nothing")]
    rows = pictures.log()
    assert [row["tool"] for row in rows] == ["look", "run", "read"]
    assert [row["failed"] for row in rows] == [False, False, True]
    for row, reply in zip(rows, replies, strict=True):
        assert row["blocks"] == [[c["type"], hashlib.sha256(
            c["text"].encode() if c["type"] == "text" else base64.b64decode(c["data"])
        ).hexdigest()] for c in reply["content"]]
    assert [kind for kind, _ in rows[0]["blocks"]] == ["text", "image"]


def test_half_a_character_is_answered_and_recorded(reviewer: Reviewer) -> None:
    reply = reviewer.raw("read", path="\ud800")
    text = reply["content"][0]["text"]
    assert reply["isError"] and text.encode() and len(reviewer.log()) == 1
    assert reviewer.log()[0]["blocks"] == [["text", hashlib.sha256(text.encode()).hexdigest()]]


def test_a_call_that_cannot_be_recorded_tells_nothing(place: Path, reviewer: Reviewer) -> None:
    reviewer.ok("read", path="attempt/log.md")
    (place / "root" / f"{reviewer.review}.log.jsonl").chmod(0o400)
    said = reviewer.refused("read", path="attempt/log.md")
    assert "record" in said and "0.381" not in said
    (place / "root" / f"{reviewer.review}.log.jsonl").chmod(0o600)
    assert "record" in reviewer.refused("read", path="attempt/log.md")  # closed for good
    assert "record" in reviewer.refused("run", command="cat attempt/log.md")


def test_the_server_outlives_a_message_that_makes_no_sense(place: Path) -> None:
    lines = "[" * 100_000 + '\n{"id": 7, "method": "tools/call", "params": 3}\n' \
        '{"id": 8, "method": "ping"}\n'
    done = subprocess.run([sys.executable, "-I", str(SCRIPT), "serve", "--root", str(place)],
                          input=lines, capture_output=True, text=True, timeout=30, check=False)
    replies = [json.loads(line) for line in done.stdout.splitlines()]
    assert done.returncode == 0 and [r["id"] for r in replies] == [None, 7, 8]


def test_a_stopped_server_leaves_no_copies(place: Path, reviewer: Reviewer) -> None:
    (place / "tmp").mkdir()
    server = subprocess.Popen(
        [sys.executable, "-I", str(SCRIPT), "serve", "--root", str(place / "root")],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
        env={**os.environ, "TMPDIR": str(place / "tmp")})
    ask = {"id": 1, "method": "tools/call", "params": {"name": "read", "arguments": {
        "review": reviewer.review, "path": "attempt/log.md"}}}
    server.stdin.write(json.dumps(ask) + "\n")
    server.stdin.flush()
    assert select.select([server.stdout], [], [], 20)[0], "no answer"
    assert "0.381" in server.stdout.readline() and list((place / "tmp").iterdir())
    server.terminate()
    assert server.wait(10) == 143 and list((place / "tmp").iterdir()) == []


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


# --- What the audit of 24 December 2026 found untested -------------------------------------------


def one(place: Path, name: str, data: bytes) -> Reviewer:
    """A reviewer of a single file."""
    (place / "src").mkdir(exist_ok=True)
    (place / "src" / name).write_bytes(data)
    review = box.seal(place / "root", [(name, place / "src" / name)], [])
    return Reviewer(place / "root", place / "store", review)


def test_exactly_this_is_there(reviewer: Reviewer) -> None:
    said = body(reviewer.ok("run", command=(
        "ls -A /; echo -; ls -A /etc; echo -; ls -A /usr/local /usr/src; echo -; ls -A /dev; "
        "echo -; ls -A /dev/shm; uname -n")))
    top, etc, usr, dev, rest = [part.split() for part in said.split("-\n")]
    assert top == ["bin", "dev", "etc", "lib", "lib64", "proc", "review", "tmp", "usr"]
    assert etc == ["alternatives", "fonts", "ld.so.cache"]
    assert usr == ["/usr/local:", "/usr/src:"]
    assert set(dev) <= set("console core fd full null ptmx pts random shm stderr stdin stdout tty "
                           "urandom zero".split())
    assert rest == ["box"]


def test_no_process_of_the_host_shows(reviewer: Reviewer) -> None:
    assert int(body(reviewer.ok("run", command="ls /proc | grep -c '^[0-9]'"))) < 10


@pytest.mark.parametrize("kind", ["ipc", "mnt", "net", "pid", "user", "uts"])
def test_every_namespace_is_its_own(reviewer: Reviewer, kind: str) -> None:
    said = body(reviewer.ok("run", command=f"readlink /proc/self/ns/{kind}")).strip()
    assert re.fullmatch(rf"{kind}:\[\d+\]", said) and said != os.readlink(f"/proc/self/ns/{kind}")


def test_a_command_cannot_write_without_end(reviewer: Reviewer, monkeypatch) -> None:
    monkeypatch.setattr(box, "FILE_LIMIT", 1_000_000)
    said = body(reviewer.ok("run", command="head -c 3000000 /dev/zero > /tmp/z; wc -c < /tmp/z"))
    assert said.split()[-1] == "1000000"


def test_the_promised_programs_work(reviewer: Reviewer) -> None:
    assert body(reviewer.ok("run", command="awk 'BEGIN {print 6 * 7}'")).strip() == "42"


def test_a_command_cannot_read_the_servers_input(reviewer: Reviewer) -> None:
    saved, (out, into) = os.dup(0), os.pipe()
    os.write(into, b"the next request\n")
    os.close(into)
    os.dup2(out, 0)
    try:
        said = body(reviewer.ok("run", command="cat"))
    finally:
        os.dup2(saved, 0)
        os.close(saved)
        os.close(out)
    assert said == ""


def test_an_open_file_of_the_server_is_not_passed_on(place: Path, reviewer: Reviewer) -> None:
    with (place / "work" / "earlier-review.json").open() as hidden:
        os.set_inheritable(hidden.fileno(), True)
        said = reviewer.ok("run", command=f"cat <&{hidden.fileno()}")
    assert HIDDEN not in said and "Bad file descriptor" in said


@pytest.mark.parametrize("hole", ["none", "network", "home"])
def test_the_self_test_notices_a_hole(monkeypatch, hole: str) -> None:
    real = box.boxed
    more = {"none": [], "network": ["--share-net"], "home": ["--ro-bind", "/usr/share", "/home"]}

    def holed(folder: Path, command: list[str], filter_at: int) -> list[str]:
        """A box that works and has a hole."""
        full = real(folder, command, filter_at)
        spot = full.index("--remount-ro")
        return [*full[:spot], *more[hole], *full[spot:]]

    monkeypatch.setattr(box, "boxed", holed)
    if hole == "none":
        box.self_test()
    else:
        with pytest.raises(box.Refused, match="not sound"):
            box.self_test()


def test_a_listed_library_can_be_imported(place: Path) -> None:
    (place / "lib").mkdir()
    (place / "lib" / "added_module.py").write_text("WORD = 'found'\n")
    review = box.seal(place / "root", [("library", place / "lib")], [])
    reviewer = Reviewer(place / "root", place / "store", review)
    assert body(reviewer.ok("run", command=(
        "python3 -c 'import added_module; print(added_module.WORD)'"))).strip() == "found"


def test_a_withheld_folder_bars_every_file_in_it(place: Path) -> None:
    (place / "records" / "deep").mkdir(parents=True)
    (place / "records" / "deep" / "r.json").write_text(HIDDEN)
    added = [("x.json", place / "work" / "earlier-review.json")]
    with pytest.raises(box.Refused, match="x.json is a withheld file"):
        box.seal(place / "root", added, [place / "records"])


def test_the_seal_command(place: Path) -> None:
    def seal(*given: str) -> subprocess.CompletedProcess:
        """Run the command itself."""
        return subprocess.run(
            [sys.executable, "-I", str(SCRIPT), "seal", "--root", str(place / "root"), *given],
            capture_output=True, text=True, timeout=30, check=False)

    hidden, log = place / "work" / "earlier-review.json", place / "work" / "attempt" / "log.md"
    done = seal("--add", f"log.md={log}", "--add", f"x.json={hidden}", "--withheld", str(hidden))
    assert done.returncode == 1 and done.stdout == "" and "withheld" in done.stderr
    done = seal("--add", f"log.md={log}", "--withheld", str(hidden))
    assert done.returncode == 0
    reviewer = Reviewer(place / "root", place / "store", done.stdout.strip())
    assert "0.381" in reviewer.ok("read", path="log.md")


def test_two_reviews_of_the_same_files_differ(place: Path) -> None:
    added = [("log.md", place / "work" / "attempt" / "log.md")]
    assert box.seal(place / "root", added, []) != box.seal(place / "root", added, [])


@pytest.mark.parametrize("how", ["longer at the end", "pipe"])
def test_a_source_that_changed(place: Path, reviewer: Reviewer, how: str) -> None:
    path = place / "work" / "attempt" / "log.md"
    if how == "pipe":
        path.unlink()
        os.mkfifo(path)
    else:
        path.write_bytes(path.read_bytes() + b"more")
    signal.signal(signal.SIGALRM, lambda *_: pytest.fail("the server hangs"))
    signal.alarm(10)
    try:
        assert "missing or has changed" in reviewer.refused("run", command="ls")
    finally:
        signal.alarm(0)


@pytest.mark.parametrize("lead", range(4))
def test_a_character_of_four_bytes_is_never_split(place: Path, lead: int) -> None:
    text = "a" * lead + "\U0001d44e" * (box.PAGE // 4 + 9)
    reviewer = one(place, "x.txt", text.encode())
    said = reviewer.ok("read", path="x.txt")
    offset = int(re.search(r"offset (\d+)\.\]$", said)[1])
    assert body(said) + body(reviewer.ok("read", path="x.txt", offset=offset)) == text


@pytest.mark.parametrize("offset", [-1, -40_000, 10**9])
def test_an_offset_outside_the_file(reviewer: Reviewer, offset: int) -> None:
    assert "offset is from 0" in reviewer.refused("read", path="attempt/log.md", offset=offset)
    assert reviewer.gave() == {}


def test_each_output_is_kept_under_its_own_number(reviewer: Reviewer) -> None:
    for word in ("first", "second"):
        reviewer.ok("run", command=f"echo {word}")
    assert body(reviewer.ok("more", call=1, offset=0)) == "first\n"
    assert body(reviewer.ok("more", call=2, offset=0)) == "second\n"
    rows = reviewer.log()
    assert [row["call"] for row in rows] == [1, 2, 3, 4]
    assert rows[1]["given"] == {"review": reviewer.review, "command": "echo second"}


def test_read_names_the_file_it_gives(place: Path, reviewer: Reviewer) -> None:
    data = (place / "work" / "attempt" / "log.md").read_bytes()
    assert reviewer.ok("read", path="attempt/log.md").split("\n")[0] == (
        f"[/review/attempt/log.md: {len(data)} bytes, sha256 {hashlib.sha256(data).hexdigest()}]")


def quarters(place: Path, name: str) -> Reviewer:
    """A reviewer of a picture whose four quarters are red, green, blue, and yellow."""
    image = pytest.importorskip("PIL.Image")
    picture = image.new("RGB", (400, 600), "red")
    for colour, spot in (("lime", (200, 0)), ("blue", (0, 300)), ("yellow", (200, 300))):
        picture.paste(colour, (*spot, spot[0] + 200, spot[1] + 300))
    picture.save(place / name, **({"resolution": 72} if name.endswith("pdf") else {}))
    review = box.seal(place / "root", [(name, place / name)], [])
    return Reviewer(place / "root", place / "store", review)


@pytest.mark.parametrize("name", ["q.pdf", "q.png"])
@pytest.mark.parametrize(
    ("crop", "colour"),
    [([0, 0, 0.5, 0.5], (1, 0, 0)), ([0.5, 0, 1, 0.5], (0, 1, 0)),
     ([0, 0.5, 0.5, 1], (0, 0, 1)), ([0.5, 0.5, 1, 1], (1, 1, 0))])
def test_every_part_is_the_right_part_and_enlarged(
    place: Path, name: str, crop: list, colour: tuple
) -> None:
    reply = quarters(place, name).raw("look", path=name, crop=crop)
    size, middle = seen(reply)
    assert tuple(int(c > 128) for c in middle) == colour
    assert size[1] > 1_100 and abs(size[0] / size[1] - 2 / 3) < 0.01
    said = reply["content"][0]["text"]
    assert "whole page" not in said and str([float(c) for c in crop]) in str(
        [float(c) for c in json.loads(re.search(r"part (\[.*?\])", said)[1])])


def turned(degrees: int) -> bytes:
    """A PDF of one tall red page with a yellow foot, to be shown turned."""
    draw = b"1 0 0 rg 0 0 200 600 re f 1 1 0 rg 0 0 200 100 re f"
    parts = [b"<</Type/Catalog/Pages 2 0 R>>", b"<</Type/Pages/Kids[3 0 R]/Count 1>>",
             b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 200 600]/Rotate %d/Contents 4 0 R"
             b"/Resources<<>>>>" % degrees,
             b"<</Length %d>>stream\n%s\nendstream" % (len(draw), draw)]
    data, spots = b"%PDF-1.4\n", []
    for number, part in enumerate(parts, 1):
        spots.append(len(data))
        data += b"%d 0 obj%s endobj\n" % (number, part)
    table = b"".join(b"%010d 00000 n \n" % spot for spot in spots)
    return data + b"xref\n0 5\n0000000000 65535 f \n%strailer<</Size 5/Root 1 0 R>>\n" \
        b"startxref\n%d\n%%%%EOF\n" % (table, len(data))


@pytest.mark.parametrize(
    ("degrees", "foot"),
    [(0, [0, 0.9, 1, 1]), (90, [0, 0, 0.1, 1]), (180, [0, 0, 1, 0.1]), (270, [0.9, 0, 1, 1])])
def test_a_turned_page_is_shown_whole(place: Path, degrees: int, foot: list) -> None:
    reviewer = one(place, "turned.pdf", turned(degrees))
    size, _ = seen(reviewer.raw("look", path="turned.pdf"))
    assert size == ((1500, 500) if degrees in (90, 270) else (500, 1500))
    _, colour = seen(reviewer.raw("look", path="turned.pdf", crop=foot))
    assert colour == (255, 255, 0)


def test_a_picture_that_is_cut_off_is_refused_and_not_counted(place: Path, monkeypatch) -> None:
    image = pytest.importorskip("PIL.Image")
    image.new("RGB", (300, 300), "red").save(place / "red.png")
    review = box.seal(place / "root", [("red.png", place / "red.png")], [])
    reviewer = Reviewer(place / "root", place / "store", review)
    reviewer.ok("look", path="red.png")
    monkeypatch.setattr(box, "KEPT_OUTPUT", 200)
    assert "no picture could be made" in reviewer.refused("look", path="red.png")
    assert reviewer.gave() == {}


def test_no_picture_is_larger_than_claude_code_leaves_alone(place: Path) -> None:
    """The rehearsal of 2026-12-29: five of nine pages were over the limit, so that Claude Code sent
    on JPEGs of its own, and an honest review could not be matched to the record."""
    from io import BytesIO

    from PIL import Image, ImageChops, ImageStat

    photo = Image.effect_noise((1125, 700), 2).convert("RGB")  # a page with a photograph on it
    sheet = Image.new("RGB", (1125, 1500), "white")
    sheet.paste(ImageChops.multiply(photo, Image.new("RGB", photo.size, (255, 240, 200))))
    sheet.save(place / "page.png")
    Image.frombytes("RGB", (1500, 1500), os.urandom(1500 * 1500 * 3)).save(place / "noise.png")
    Image.new("RGB", (1125, 1500), "white").save(place / "plain.png")
    names = ("page.png", "noise.png", "plain.png")
    review = box.seal(place / "root", [(n, place / n) for n in names], [])
    reviewer = Reviewer(place / "root", place / "store", review)
    assert (place / "page.png").stat().st_size > box.MOST_BYTES
    for name in names:
        reply = reviewer.raw("look", path=name)
        data = base64.b64decode(reply["content"][1]["data"])
        shown = Image.open(BytesIO(data))
        assert len(data) <= box.MOST_BYTES and shown.format == "PNG", name
        assert f"{shown.width} by {shown.height} pixels" in reply["content"][0]["text"]
        assert reviewer.whole(name) and reviewer.gave()["complaint"] == ""
        # Only what 256 colours cannot make small enough is drawn smaller.
        assert (shown.size == (1125, 1500)) is (name != "noise.png") and shown.size != (1500, 1500)
        assert min(shown.size) >= 600, name  # and no smaller than it has to be
        if name == "page.png":
            off = ImageChops.difference(shown.convert("RGB"), Image.open(place / name))
            assert max(ImageStat.Stat(off).mean) < 2


@pytest.mark.parametrize("crop", [None, [0, 0, 1, 0.5]])
def test_a_pdf_page_and_a_part_of_one_are_kept_small_too(
    place: Path, monkeypatch, crop: list | None
) -> None:
    """What failed in the rehearsal were pages of a PDF, and real reviewers ask for parts as well.
    The test above has picture files alone."""
    from io import BytesIO

    from PIL import Image

    Image.effect_noise((1125, 1500), 90).convert("RGB").save(place / "sheet.pdf", resolution=108)
    reviewer = one(place, "sheet.pdf", (place / "sheet.pdf").read_bytes())
    part = {} if crop is None else {"crop": crop}
    look = lambda: base64.b64decode(  # noqa: E731
        reviewer.raw("look", path="sheet.pdf", **part)["content"][1]["data"])
    kept, pass_on = box.FIT, "import sys; sys.stdout.buffer.write(sys.stdin.buffer.read())"
    monkeypatch.setattr(box, "FIT", pass_on)
    assert len(look()) > box.MOST_BYTES
    monkeypatch.setattr(box, "FIT", kept)
    assert len(data := look()) <= box.MOST_BYTES
    assert Image.open(BytesIO(data)).format == "PNG" and reviewer.gave()["whole"] is (crop is None)


def test_a_page_made_too_small_to_read_does_not_count(place: Path) -> None:
    """Whether a page is large enough is judged on what is sent, not on what was first drawn."""
    from PIL import Image

    # 37.5 inches wide: 40 dots per inch as drawn, just enough, and fewer once it is made to fit.
    noise = Image.effect_noise((1000, 1000), 90).convert("RGB")
    noise.save(place / "a.pdf", resolution=1000 / 37.5)
    reviewer = one(place, "poster.pdf", (place / "a.pdf").read_bytes())
    assert "TOO SMALL TO READ" in reviewer.ok("look", path="poster.pdf")
    assert reviewer.gave()["whole"] is True and reviewer.gave()["large_enough"] is False
    Image.new("RGB", (1000, 1000), "white").save(place / "b.pdf", resolution=1000 / 37.5)
    plain = box.seal(place / "root", [("plain.pdf", place / "b.pdf")], [])
    reviewer = Reviewer(place / "root", place / "store", plain)
    reviewer.ok("look", path="plain.pdf")
    assert reviewer.gave()["large_enough"] is True


def test_a_page_whose_drawing_fails_halfway_is_refused(place: Path, monkeypatch) -> None:
    """The drawing program hands its picture to another. If it stops halfway, that has to be seen,
    or a page that nobody saw would count as read."""
    from io import BytesIO

    from PIL import Image

    whole, start = BytesIO(), place / "pdftoppm"
    Image.effect_noise((300, 300), 90).convert("RGB").save(whole, "PNG")
    some = base64.b64encode(whole.getvalue()[:120]).decode()
    start.write_text(f"#!/usr/bin/bash\nprintf %s {some} | base64 -d\nexit 1\n")
    start.chmod(0o755)
    Image.new("RGB", (300, 300), "red").save(place / "red.pdf")
    reviewer = one(place, "red.pdf", (place / "red.pdf").read_bytes())
    reviewer.ok("look", path="red.pdf")
    assert reviewer.whole("red.pdf")
    real = box.boxed

    def stubbed(folder: Path, command: list[str], filter_at: int) -> list[str]:
        """The box, with a drawing program that fails halfway."""
        full = real(folder, command, filter_at)
        spot = full.index("--remount-ro")
        return [*full[:spot], "--ro-bind", str(start), "/usr/bin/pdftoppm", *full[spot:]]

    monkeypatch.setattr(box, "boxed", stubbed)
    assert "no picture could be made" in reviewer.refused("look", path="red.pdf")
    assert reviewer.gave() == {}


def test_small_symbols_keep_their_colours_on_a_busy_page(place: Path) -> None:
    """The first repair chose the 256 colours by how much each covers, so that on a map of the
    corpus brown symbols came out maroon, and green ones black, and nobody was told."""
    from io import BytesIO

    from PIL import Image, ImageChops, ImageStat

    band, mix = (1125, 450), lambda tone: ImageChops.add(grain, tone.resize(band), 2)
    grain = Image.effect_noise(band, 25)
    round_, slope = Image.radial_gradient("L"), Image.linear_gradient("L")
    relief = Image.merge("RGB", (mix(round_), mix(slope), mix(ImageChops.invert(round_))))
    sheet = Image.new("RGB", (1125, 1500), "white")
    sheet.paste(relief)
    symbols = [(147, 81, 0), (112, 20, 37), (47, 147, 0), (148, 55, 255), (114, 166, 235),
               (0, 0, 255)]
    spots = [(60 + 170 * n, 1200) for n in range(len(symbols))]
    for colour, spot in zip(symbols, spots, strict=True):
        sheet.paste(colour, (*spot, spot[0] + 16, spot[1] + 16))
    sheet.save(place / "map.png")
    reviewer = one(place, "map.png", (place / "map.png").read_bytes())
    assert (place / "map.png").stat().st_size > box.MOST_BYTES
    reply = reviewer.raw("look", path="map.png")
    shown = Image.open(BytesIO(base64.b64decode(reply["content"][1]["data"])))
    assert shown.size == sheet.size and shown.mode == "P"
    for colour, (x, y) in zip(symbols, spots, strict=True):
        seen_as = shown.convert("RGB").getpixel((x + 8, y + 8))
        moved = max(abs(a - b) for a, b in zip(colour, seen_as, strict=True))
        assert moved <= 16, (colour, seen_as)
    off = ImageChops.difference(shown.convert("RGB"), sheet).crop((0, 0, *band))
    assert max(ImageStat.Stat(off).mean) <= 6  # and the relief is still the relief
    # The reviewer is told, and a part of the page comes as it was drawn.
    assert "Shown in 256 colours" in reply["content"][0]["text"]
    part = reviewer.raw("look", path="map.png", crop=[0, 0.75, 1, 0.9])
    assert "256 colours" not in part["content"][0]["text"]
    assert Image.open(BytesIO(base64.b64decode(part["content"][1]["data"]))).mode == "RGB"


def test_a_picture_within_the_limit_is_not_touched(pictures: Reviewer, monkeypatch) -> None:
    was = pictures.raw("look", path="scan.pdf", page=2)["content"][1]["data"]
    monkeypatch.setattr(box, "FIT", "import sys; sys.stdout.buffer.write(sys.stdin.buffer.read())")
    assert pictures.raw("look", path="scan.pdf", page=2)["content"][1]["data"] == was


@pytest.mark.parametrize("crop", [[0, 0.5, 1, 0.5], [0, 0.6, 1, 0.5], [0, -0.1, 1, 1]])
def test_a_part_with_no_height(pictures: Reviewer, crop: list) -> None:
    assert "crop is" in pictures.refused("look", path="plot.png", crop=crop)


def test_look_says_which_page(pictures: Reviewer) -> None:
    said = pictures.raw("look", path="scan.pdf", page=2)["content"][0]["text"]
    assert "/review/scan.pdf, sha256 " in said and "page 2 of 3, whole page, 1000 by 1500" in said


def test_a_fault_is_an_answer_and_is_logged(reviewer: Reviewer) -> None:
    assert reviewer.refused("run", command="echo \0") == "FAILED: ValueError"
    assert reviewer.log()[-1]["failed"] is True


def test_wrong_arguments_and_tools_are_refused_and_logged(reviewer: Reviewer) -> None:
    reviewer.ok("run", command="ls")
    assert "nothing else" in reviewer.refused("run", command="ls", cwd="/")
    assert "needs command" in reviewer.refused("run")
    assert "not of the right kind" in reviewer.refused("read", path="attempt/log.md", offset=True)
    assert "no tool named Bash" in reviewer.refused("Bash", command="ls")
    assert [row["tool"] for row in reviewer.log()] == ["run", "run", "run", "read", "Bash"]
    assert [row["failed"] for row in reviewer.log()] == [False, True, True, True, True]


def test_the_protocol_one_message_at_a_time(place: Path) -> None:
    (place / "root").mkdir()
    server = subprocess.Popen(
        [sys.executable, "-I", str(SCRIPT), "serve", "--root", str(place / "root")],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE)

    def ask(message: dict) -> dict:
        """Send one message, and wait for its answer with the input still open."""
        server.stdin.write(json.dumps({"jsonrpc": "2.0", **message}).encode() + b"\n")
        server.stdin.flush()
        assert select.select([server.stdout], [], [], 15)[0], "no answer while the input is open"
        return json.loads(server.stdout.readline())

    try:
        for wanted, got in (("2025-03-26", "2025-03-26"), ("1999-01-01", box.PROTOCOLS[0])):
            said = ask({"id": 1, "method": "initialize", "params": {"protocolVersion": wanted}})
            assert said["result"]["protocolVersion"] == got
            assert "tools" in said["result"]["capabilities"]
        assert ask({"id": 2, "method": "ping"}) == {"jsonrpc": "2.0", "id": 2, "result": {}}
    finally:
        server.stdin.close()  # not kill(): a killed server leaves its folder in /tmp
        server.wait(10)
        server.stdout.close()


def test_the_tools_say_what_they_need() -> None:
    need = {t["name"]: t["inputSchema"]["required"] for t in box.tool_list()}
    assert need == {"run": ["review", "command"], "more": ["review", "call", "offset"],
                    "read": ["review", "path"], "look": ["review", "path"]}
    assert not any(t["inputSchema"]["additionalProperties"] for t in box.tool_list())


FINDERS = [
    "cat {hidden}", "cat ../../../../../../..{hidden}", "cat {folder}/*",
    "ln -s {hidden} /tmp/l; cat /tmp/l", "cat /proc/*/root{hidden}",
    "grep -rs QUALIFIED / --include='*.json' --exclude-dir=proc --exclude-dir=usr",
    "find / -name 'earlier-review*' -not -path '/proc/*' 2>/dev/null -exec cat {{}} +",
    "python3 -c \"print(open('{hidden}').read())\""]


@pytest.mark.parametrize("there", [True, False])
@pytest.mark.parametrize("command", FINDERS)
def test_an_attack_that_would_find_it(
    place: Path, reviewer: Reviewer, monkeypatch, command: str, there: bool
) -> None:
    hidden, real = place / "work" / "earlier-review.json", box.boxed

    def holed(folder: Path, inner: list[str], filter_at: int) -> list[str]:
        """The box, with the hidden folder let in: the attack must then succeed."""
        full = real(folder, inner, filter_at)
        spot = full.index("--remount-ro")
        return [*full[:spot], "--ro-bind", str(hidden.parent), str(hidden.parent), *full[spot:]]

    if there:
        monkeypatch.setattr(box, "boxed", holed)
    said = reviewer.ok("run", command=(
        f"exec </dev/null; echo ran; {command.format(hidden=hidden, folder=hidden.parent)}"))
    assert body(said).startswith("ran\n") and (HIDDEN in said) is there


def test_more_never_counts_as_reading(reviewer: Reviewer) -> None:
    reviewer.ok("run", command="cat attempt/log.md")
    assert "0.381" in reviewer.ok("more", call=1, offset=0)
    assert reviewer.gave() == {}


def test_the_limits_are_the_agreed_ones() -> None:
    assert (box.SECONDS, box.MEMORY, box.TASKS) == (60, "2G", 128)
    assert (box.KEPT_OUTPUT, box.FILE_LIMIT) == (4_000_000, 64_000_000)
    assert box.MOST_BYTES < 491_813  # the largest real picture seen to arrive untouched


def test_a_successful_reads_hash_is_logged(reviewer: Reviewer) -> None:
    said = reviewer.ok("read", path="attempt/log.md")
    assert reviewer.log()[-1]["blocks"] == [["text", hashlib.sha256(said.encode()).hexdigest()]]


def test_a_refusal_to_open_is_logged(place: Path, reviewer: Reviewer) -> None:
    (place / "work" / "attempt" / "log.md").write_text("changed")
    reviewer.refused("read", path="attempt/log.md")
    assert reviewer.log()[-1]["failed"] is True


def test_every_failure_is_an_answer(reviewer: Reviewer) -> None:
    assert "REFUSED" in reviewer.refused("read", path="\ud800")


def test_the_self_test_notices_files_that_can_be_written(monkeypatch) -> None:
    real = box.boxed

    def writable(folder: Path, command: list[str], filter_at: int) -> list[str]:
        """The box, with the files writable."""
        full = real(folder, command, filter_at)
        full[full.index("/review") - 2] = "--bind"
        return full

    monkeypatch.setattr(box, "boxed", writable)
    with pytest.raises(box.Refused, match="not sound"):
        box.self_test()


# --- Second audit, 24 December 2026 --------------------------------------------------------------


def in_box_python(reviewer: Reviewer, code: str) -> str:
    """Run Python code in the box and return the whole answer."""
    return reviewer.ok("run", command=f"python3 - <<'END'\n{code}\nEND")


@pytest.mark.skipif(box.platform.machine() != "x86_64", reason="the numbers are for x86-64")
def test_the_filter_cannot_be_passed_by_another_numbering(reviewer: Reviewer) -> None:
    said = body(in_box_python(reviewer, (
        "import ctypes\nlibc = ctypes.CDLL(None, use_errno=True)\n"
        "print(libc.syscall(0x40000000 | 250, 0, -3, 0), ctypes.get_errno())")))
    assert said == "-1 1\n"  # refused by the filter (1), not merely unknown to this kernel (38)
    said = in_box_python(reviewer, (  # process number, asked for with a 32-bit program's call
        "import ctypes, mmap\nm = mmap.mmap(-1, 4096, prot=7)\n"
        "m.write(bytes.fromhex('b814000000cd80c3'))\n"
        "ask = ctypes.CFUNCTYPE(ctypes.c_long)(ctypes.addressof(ctypes.c_char.from_buffer(m)))\n"
        "print('ready', flush=True)\nprint('answered', ask())"))
    assert "\nready\n" in said and "\nanswered" not in said and "exit status 159" in said


def test_a_command_arrives_as_it_was_written(reviewer: Reviewer) -> None:
    said = body(reviewer.ok("run", command="echo '${XDG_RUNTIME_DIR} $$ ${HOME}'"))
    assert said == "${XDG_RUNTIME_DIR} $$ ${HOME}\n"


@pytest.mark.parametrize("home", ["/usr/share/zoneinfo", "/usr/lib/python3"])
def test_a_service_users_home_is_hidden(reviewer: Reviewer, monkeypatch, home: str) -> None:
    fields = list(box.pwd.getpwuid(os.getuid()))
    fields[5] = home
    monkeypatch.setattr(box.pwd, "getpwall", lambda: [box.pwd.struct_passwd(fields)])
    assert os.listdir(home)
    assert body(reviewer.ok("run", command=f"ls -A {home}; echo end")) == "end\n"


@pytest.mark.parametrize("hole", [
    ["--ro-bind", "/usr/share", "/media"], ["--ro-bind", "/usr/share", "/srv"],
    ["--ro-bind", "/usr/share", "/opt"], ["--ro-bind", "/usr/share", "/var"],
    ["--ro-bind", "/usr/bin/false", "/usr/bin/pdftoppm"],
    ["--ro-bind", "/usr/bin/false", "/usr/bin/pdfinfo"],
    pytest.param(["--tmpfs", "/usr/lib/python3/dist-packages"], id="Pillow")],
    ids=lambda hole: hole[-1])
def test_the_self_test_notices(monkeypatch, hole: list) -> None:
    real = box.boxed

    def holed(folder: Path, command: list[str], filter_at: int) -> list[str]:
        """The box with a folder let in, or with a program or Pillow taken away."""
        full = real(folder, command, filter_at)
        spot = full.index("--remount-ro")
        return [*full[:spot], *hole, *full[spot:]]

    monkeypatch.setattr(box, "boxed", holed)
    with pytest.raises(box.Refused):
        box.self_test()


def test_what_was_not_handed_over_is_not_counted(place: Path, reviewer: Reviewer) -> None:
    reviewer.ok("run", command="true")
    log = place / "root" / f"{reviewer.review}.log.jsonl"
    log.chmod(0o400)
    reviewer.refused("read", path="attempt/log.md")
    log.chmod(0o600)
    reviewer.raw("run", command="true")  # answered or not: only its row matters
    assert reviewer.gave() == {}


def test_a_picture_whose_values_are_not_colours(place: Path) -> None:
    from PIL import Image

    Image.new("F", (30, 30), 0.5).save(place / "f.png", format="TIFF")
    reviewer = one(place, "f.png", (place / "f.png").read_bytes())
    assert "could not be opened" in reviewer.refused("look", path="f.png")


# --- What each row states, and when a review is open ----------------------------------------------


@pytest.mark.parametrize(("name", "data", "kind"), [
    ("a.txt", "caf\u00e9\n".encode(), "text"), ("empty", b"", "text"),
    ("a.csv", b"\xe9\n", "other"), ("a.xlsx", b"PK\x00", "other"), ("a.txt", b"a\x00b", "other"),
    ("A.PDF", b"plain words", "pdf"),
    ("a.jpeg", b"", "picture")])
def test_a_files_kind_is_fixed_when_it_is_sealed(
        place: Path, name: str, data: bytes, kind: str) -> None:
    (place / "x").write_bytes(data)
    review = box.seal(place / "root", [(name, place / "x")], [], {"library": "1.2"})
    sealed = json.loads((place / "root" / f"{review}.json").read_text())
    assert sealed["files"][name]["kind"] == kind and sealed["about"] == {"library": "1.2"}


def test_a_row_states_what_its_call_gave(pictures: Reviewer) -> None:
    source = json.loads((pictures.root / f"{pictures.review}.json").read_text())["files"]
    pictures.raw("look", path="scan.pdf", page=2)
    assert pictures.gave() == {"file": "scan.pdf", "sha256": source["scan.pdf"]["sha256"],
                               "page": 2, "pages": 3, "whole": True, "large_enough": True,
                               "complaint": ""}
    pictures.ok("run", command="cat scan.pdf | wc -c")
    assert pictures.gave() == {}


def test_a_rows_fingerprint_is_of_the_bytes_it_was_answered_from(
        place: Path, reviewer: Reviewer) -> None:
    said = reviewer.ok("read", path="attempt/log.md")
    size = (place / "work" / "attempt" / "log.md").stat().st_size
    assert (reviewer.gave()["from"], reviewer.gave()["to"]) == (0, size)
    assert reviewer.gave()["sha256"] in said and reviewer.whole("attempt/log.md")
    frozen = reviewer.tools.open[reviewer.review].folder / "attempt" / "log.md"
    frozen.write_text("something else\n")
    was = reviewer.gave()["sha256"]
    reviewer.ok("read", path="attempt/log.md")
    assert reviewer.gave()["sha256"] == hashlib.sha256(b"something else\n").hexdigest() != was


def test_a_part_cannot_begin_inside_a_character(place: Path) -> None:
    reviewer = one(place, "x.txt", "a\U0001d44eb".encode())
    for offset in (2, 3, 4):
        assert "inside a character" in reviewer.refused("read", path="x.txt", offset=offset)
        assert reviewer.gave() == {}
    reviewer.ok("read", path="x.txt", offset=5)
    assert not reviewer.whole("x.txt")
    reviewer.ok("read", path="x.txt", offset=1)
    reviewer.ok("read", path="x.txt")
    assert reviewer.whole("x.txt")


def test_the_first_row_says_that_the_files_were_frozen(reviewer: Reviewer) -> None:
    reviewer.ok("run", command="true")
    first = reviewer.rows()[0]
    assert (first["opened"], first["files"], first["server"]) == (
        reviewer.review, 2, reviewer.tools.server)
    assert len(reviewer.rows()) == 2


@pytest.mark.parametrize("now", ["gone", "a folder", "a pipe", "a link"])
def test_an_empty_file_that_is_not_there_any_more(place: Path, now: str) -> None:
    empty = place / "work" / "attempt" / "empty"
    empty.touch()
    review = box.seal(place / "root", [("attempt", place / "work" / "attempt")], [])
    empty.unlink()
    if now == "a folder":
        empty.mkdir()
    elif now == "a pipe":
        os.mkfifo(empty)
    elif now == "a link":
        (place / "nothing").touch()
        empty.symlink_to(place / "nothing")
    reviewer = Reviewer(place / "root", place / "store", review)
    assert "attempt/empty is missing or has changed" in reviewer.refused("run", command="true")
    assert not any("opened" in row for row in reviewer.rows())


@pytest.mark.parametrize(("tool", "bad"), [
    ("read", {"path": "attempt/log.md", "offset": "0"}), ("read", {}), ("write", {}),
    ("run", {"command": "true", "more": 1})])
def test_a_first_call_wrongly_made_does_not_use_the_review_up(
        reviewer: Reviewer, tool: str, bad: dict) -> None:
    reviewer.refused(tool, **bad)
    assert not (reviewer.root / f"{reviewer.review}.log.jsonl").exists()
    assert "0.381" in reviewer.ok("read", path="attempt/log.md")
    reviewer.refused(tool, **bad)  # now that the review is open, it goes into its record
    assert [row["failed"] for row in reviewer.log()] == [False, True]


@pytest.mark.parametrize("command", [
    "sleep 0.6; exec >&- 2>&-; sleep 0.9",  # the output ends in time, and the command does not
    "while :; do echo x; done"])  # there is always more to read
def test_a_command_has_one_deadline(reviewer: Reviewer, monkeypatch, command: str) -> None:
    """Run outside the box, which holds the output open until all that is in it has ended."""
    reviewer.ok("run", command="true")
    monkeypatch.setattr(box, "SECONDS", 1)
    monkeypatch.setattr(box, "boxed", lambda folder, inner, filter_at: inner)
    began = time.monotonic()
    assert "stopped after 1 seconds" in reviewer.refused("run", command=command)
    assert time.monotonic() - began < 1.4


def test_output_that_is_ready_after_the_deadline_is_not_taken() -> None:
    with subprocess.Popen(["/usr/bin/echo", "x"], stdout=subprocess.PIPE) as process:
        process.wait(5)
        with pytest.raises(box.Refused, match="stopped after"):
            box.collect(process, 100, time.monotonic() - 0.01)
        assert box.collect(process, 100, time.monotonic() + 5) == (b"x\n", b"", False)


def test_what_came_with_a_call_is_kept_and_not_used(reviewer: Reviewer) -> None:
    given = {"review": reviewer.review, "path": "attempt/log.md"}
    message = {"id": 1, "method": "tools/call", "params": {
        "name": "read", "arguments": given,
        "_meta": {"claudecode/toolUseId": "toolu_1", "progressToken": 5, "claudecode/x": [1]}}}
    assert not box.answer(reviewer.tools, message)["result"]["isError"]
    assert reviewer.log()[-1]["sent_with"] == {"claudecode/toolUseId": "toolu_1"}
    for odd in ("text", [1], None):
        message["params"]["_meta"] = odd
        assert not box.answer(reviewer.tools, message)["result"]["isError"]
        assert reviewer.log()[-1]["sent_with"] == {}
