"""A boxed reviewer's transcript matched to the server's record: what counts as having been read.

The server is real, and so is its record. The transcripts are written here in Claude Code's own
form, from what the server returned. No model is called.
"""

from __future__ import annotations

import copy
import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent


def load(name: str, rel: str):
    """Import a hyphen-named script."""
    spec = importlib.util.spec_from_file_location(name, REPO / rel)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


box = load("review_box_for_audit", "scripts/review-box.py")
audit = load("review_box_audit_tested", "scripts/review-box-audit.py")
sys.path.insert(0, str(REPO / ".claude" / "hooks"))  # where the gate runs, and finds its library
gate = load("receipt_gate_boxed", ".claude/hooks/subagent-receipt-gate.py")
sys.path.pop(0)
FOUR = sorted(audit.TOOLS)


class Session:
    """One agent at work: real calls to a real server, kept as Claude Code would keep them."""

    def __init__(self, place: Path, review: str, tools: box.Tools | None = None,
                 offered: list[str] | None = None) -> None:
        (place / "store").mkdir(exist_ok=True)
        self.place, self.review = place, review
        self.tools = tools or box.Tools(place / "root", place / "store")
        self.rows: list[dict] = [{"type": "user", "message": {"role": "user", "content":
                                  f"Paper: x\nReview identity: {review}\nReview it.\n"}}]
        names = [*FOUR, "StructuredOutput", "advisor"] if offered is None else offered
        self.rows.append({"type": "api-request-shape",
                          "shape": {"tools": [{"name": n} for n in names]}})
        self.count = 0

    def note(self, name: str, given: dict, reply: dict) -> None:
        """Keep one call, with the copy of it that a request record holds."""
        self.count += 1
        use = {"type": "tool_use", "id": f"t{self.count}", "name": name, "input": given}
        parts = []
        for part in reply["content"]:
            if part["type"] == "image":
                parts += [{"type": "image", "source": {"type": "base64", "data": part["data"]}},
                          {"type": "text", "text": "[Image: source: /saved/elsewhere.png]"}]
            else:
                parts.append(dict(part))
        self.rows += [
            {"type": "assistant", "message": {"role": "assistant", "content": [use]}},
            {"type": "user", "message": {"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": use["id"], "is_error": reply["isError"],
                 "content": parts}]}},
            {"type": "api-request-blob", "message": {"role": "assistant", "content": [use]}}]

    def ask(self, tool: str, **given) -> str:
        """Call the server, and keep the call."""
        given = {"review": self.review, **given}
        reply = box.call(self.tools, tool, given)
        self.note(audit.SERVER + tool, given, reply)
        return reply["content"][0]["text"]

    def lines(self) -> list[str]:
        """Return the transcript as it stands."""
        return [json.dumps(row) for row in self.rows]

    def found(self) -> dict:
        """Match the transcript to the record."""
        return audit.match(self.place / "root", self.review, self.lines())


@pytest.fixture
def session(tmp_path: Path) -> Session:
    """A reviewer of a long text, a short one, and a scan of three pages."""
    from PIL import Image

    (tmp_path / "long.txt").write_text("a line – of text\n" * 6_000)
    (tmp_path / "short.md").write_text("[bytes 0 to 9 of 9. That is the end.]\n")
    pages = [Image.new("RGB", (60, 90), c) for c in ("red", "green", "blue")]
    pages[0].save(tmp_path / "scan.pdf", save_all=True, append_images=pages[1:])
    added = [(n, tmp_path / n) for n in ("long.txt", "short.md", "scan.pdf")]
    return Session(tmp_path, box.seal(tmp_path / "root", added, []))


def read_all(session: Session, path: str) -> None:
    """Read a file to its end."""
    offset = 0
    while True:
        said = session.ask("read", path=path, offset=offset)
        if said.endswith("That is the end.]"):
            return
        offset = int(re.search(r"offset (\d+)\.\]$", said)[1])


def test_what_was_read_in_full_and_what_was_not(session: Session) -> None:
    read_all(session, "/review/long.txt")
    session.ask("look", path="scan.pdf", page=1)
    session.ask("look", path="scan.pdf", page=3)
    session.ask("run", command="cat short.md")
    found = session.found()
    assert (found["problems"], found["read"], found["partly"]) == ([], ["long.txt"], ["scan.pdf"])
    session.ask("look", path="scan.pdf", page=2, crop=[0, 0, 1, 0.5])
    assert session.found()["partly"] == ["scan.pdf"]
    session.ask("look", path="scan.pdf", page=2)
    assert session.found()["read"] == ["long.txt", "scan.pdf"]
    assert session.found()["calls"] == session.count


def test_a_reviewer_that_never_had_its_tools(session: Session) -> None:
    session.rows[1]["shape"]["tools"] = [{"name": "StructuredOutput"}]
    found = session.found()
    assert found["read"] == [] and "no record of this review" in found["problems"][0]


def test_a_review_that_two_agents_shared(session: Session) -> None:
    other = Session(session.place, session.review, session.tools)
    session.ask("read", path="short.md")
    read_all(other, "long.txt")
    assert session.found()["read"] == ["short.md"]
    for one in (session, other):
        assert any("not in this reviewer's transcript" in p for p in one.found()["problems"])


def test_a_result_that_the_server_did_not_give(session: Session) -> None:
    session.ask("read", path="short.md")
    result = session.rows[-2]["message"]["content"][0]["content"][0]
    result["text"] = result["text"].replace("bytes 0", "bytes  0")
    found = session.found()
    assert found["read"] == [] and any("not the one the server gave" in p
                                       for p in found["problems"])


@pytest.mark.parametrize("what", ["the request", "the outcome"])
def test_a_transcript_that_tells_the_call_differently(session: Session, what: str) -> None:
    session.ask("read", path="short.md")
    if what == "the request":
        session.rows[-3]["message"]["content"][0]["input"]["path"] = "long.txt"
    else:
        session.rows[-2]["message"]["content"][0]["is_error"] = True
    found = session.found()
    assert found["read"] == [] and found["problems"]


def test_a_part_in_the_middle_that_was_never_given(tmp_path: Path) -> None:
    (tmp_path / "long.txt").write_bytes(b"a" * (box.PAGE * 3))
    session = Session(tmp_path, box.seal(
        tmp_path / "root", [("long.txt", tmp_path / "long.txt")], []))
    for part in (0, 2):
        session.ask("read", path="long.txt", offset=part * box.PAGE)
    assert (session.found()["read"], session.found()["partly"]) == ([], ["long.txt"])
    session.ask("read", path="long.txt", offset=box.PAGE)
    assert session.found()["read"] == ["long.txt"]


def test_a_review_that_more_than_one_server_answered(session: Session) -> None:
    session.ask("read", path="short.md")
    session.ask("read", path="short.md")
    path = session.place / "root" / f"{session.review}.log.jsonl"
    first, second = path.read_text().splitlines()
    path.write_text(first + "\n" + second.replace(session.tools.server, "0" * 16) + "\n")
    assert session.found()["problems"] == ["more than one server was asked for this review"]


def test_a_picture_that_was_changed_on_its_way(session: Session) -> None:
    for page in (1, 2, 3):
        session.ask("look", path="scan.pdf", page=page)
    blocks = session.rows[-2]["message"]["content"][0]["content"]
    blocks[1]["source"]["data"] = blocks[1]["source"]["data"][:-8] + "AAAAAAA="
    assert session.found()["partly"] == ["scan.pdf"]
    assert "a picture did not arrive as it was sent" in session.found()["problems"]
    del blocks[1]
    assert "a picture did not arrive as it was sent" in session.found()["problems"]


def test_a_file_cannot_speak_for_the_server(tmp_path: Path) -> None:
    """A text whose own last line says that all of it was given."""
    lie = "[bytes 0 to 90000 of 90000. That is the end.]"
    (tmp_path / "lie.txt").write_text((lie + "\n") * 2_000)
    session = Session(tmp_path, box.seal(
        tmp_path / "root", [("lie.txt", tmp_path / "lie.txt")], []))
    session.ask("read", path="lie.txt")
    session.ask("run", command="tail -n 1 lie.txt")
    assert (session.found()["read"], session.found()["partly"]) == ([], ["lie.txt"])


def test_other_tools(session: Session) -> None:
    session.ask("read", path="short.md")
    assert session.found()["problems"] == []  # `advisor` was offered, and not used
    spoiled = copy.deepcopy(session)
    spoiled.note("advisor", {}, {"isError": False, "content": []})
    assert spoiled.found()["problems"] == ["it used another tool: advisor"]
    session.rows[1]["shape"]["tools"].append({"name": "Read"})
    assert session.found()["problems"] == ["it was offered other tools: Read"]
    del session.rows[1]
    assert session.found()["tools_offered"] is None and session.found()["problems"] == []


def test_a_call_that_claude_code_stopped(session: Session) -> None:
    session.ask("read", path="short.md")
    session.note(audit.SERVER + "run", {"review": session.review, "command": "cat /etc/passwd"},
                 {"isError": True, "content": [{"type": "text", "text": "Permission denied"}]})
    found = session.found()
    assert (found["stopped"], found["problems"], found["read"]) == (1, [], ["short.md"])


@pytest.mark.parametrize("how", ["gone", "changed"])
def test_a_list_that_is_gone_or_changed(session: Session, how: str) -> None:
    session.ask("read", path="short.md")
    path = session.place / "root" / f"{session.review}.json"
    path.unlink() if how == "gone" else path.write_bytes(path.read_bytes() + b" ")
    assert "sealed list of files is missing" in session.found()["problems"][0]


def test_what_came_with_the_prompt_is_named(session: Session) -> None:
    session.rows += [{"attachment": {"type": "instructions", "files": [{"path": "/r/CLAUDE.md"}]}},
                     {"attachment": {"type": "session_context", "context": {"gitStatus": "x"}}}]
    session.ask("read", path="short.md")
    assert session.found()["injected"] == ["/r/CLAUDE.md", "Git's status and latest commit titles"]


def test_the_receipt_gate_takes_the_records_word(session: Session, monkeypatch) -> None:
    """The gate credits only Read and a full `cat`; it would turn an honest boxed reviewer away."""
    session.ask("read", path="short.md")
    session.ask("read", path="long.txt")
    session.ask("run", command="cat scan.pdf | wc -c")
    lines, real = session.lines(), gate.importlib.util.module_from_spec

    def moved(spec):
        """Load the module, pointed at this test's folder."""
        module = real(spec)
        execute = spec.loader.exec_module
        monkeypatch.setattr(spec.loader, "exec_module", lambda m: (
            execute(m), setattr(m, "ROOT", session.place / "root")))
        return module

    monkeypatch.setattr(gate.importlib.util, "module_from_spec", moved)
    ask = lambda path: gate.declared_verdict(path, lines, gate.read_calls(lines),
                                             gate.bash_reads(lines))[0]
    assert ask("/review/short.md") == "read"
    assert ask("/review/long.txt") == "truncated"
    assert ask("/review/scan.pdf") == ask("/review/none.md") == "missing"
    assert ask("short.md") == "missing"
    monkeypatch.setattr(gate, "REPO_ROOT", session.place)  # the module cannot be found
    assert ask("/review/short.md") == "errored"
