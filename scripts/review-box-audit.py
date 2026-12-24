#!/usr/bin/env python3
"""What a boxed reviewer was really given: its transcript matched to the server's own record.

Design: ``wiki/planning/reviewer-readable-inputs-design.md``. The server, ``review-box.py``, logs
each call before it answers, with the sha256 of what it returned. The transcript shows what reached
the reviewer. Only what is in both counts. So a reviewer that never had its tools, and answered from
its prompt, is found out (the probe of 2026-12-24), and so is a review that two agents shared.

The receipt gate, ``reconcile-run.py``, and ``audit-run`` all use this module, so that they cannot
disagree. Nothing here trusts what the reviewer says about itself.

Usage: python3 review-box-audit.py ROOT REVIEW TRANSCRIPT
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

#: Where the lane seals reviews, and where the reviewer's definition starts the server.
ROOT = Path("~/.local/state/llmr-review-box")
SERVER = "mcp__review-box__"
TOOLS = frozenset(SERVER + name for name in ("run", "more", "read", "look"))
ANSWER = "StructuredOutput"
#: Offered by Claude Code to every agent when it is switched on. It is a second model that sees only
#: the agent's own conversation, so it can open nothing; but a pinned reviewer must not consult it.
NEVER_USED = frozenset({"advisor"})
IDENTITY_RE = re.compile(r"^\s*Review identity: ([0-9a-f]{64})$", re.MULTILINE)
END_RE = re.compile(r"\[bytes (\d+) to (\d+) of (\d+)\. (?:That is the end|NOT THE END).*\]")
WRONG_RE = re.compile(r"\[DRAWN WITH ERRORS, so something on the page may be missing: ")
#: The kinds of block that a conversation is known to be made of. Anything ending in `_tool_use`
#: is a call: the API records those that Anthropic's side answers, the advisor's too, as
#: `server_tool_use`.
BLOCKS = frozenset({"text", "thinking", "redacted_thinking", "tool_use", "tool_result", "image"})
#: What Claude Code is known to give an agent besides its prompt, that says nothing of a study.
ORDINARY = frozenset({
    "environment", "model", "auto_mode_rules", "date", "credential_org", "prompt_snapshot",
    "structured_output", "hook_success", "remote_session_change"})
PAGE_RE = re.compile(r"(\d+) of (\d+), whole page, \d+ by \d+ pixels\. ")


def digest(data: bytes) -> str:
    """Return the sha256 of exact bytes."""
    return hashlib.sha256(data).hexdigest()


def entries(lines: list[str]) -> list[dict]:
    """Return a transcript's rows that can be read."""
    found = []
    for line in lines:
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(row, dict):
            found.append(row)
    return found


def calls(rows: list[dict]) -> list[dict]:
    """Return each tool call with its result: ``{name, input, errored, texts, images}``.

    Only the conversation itself is read. Claude Code also keeps a record of each request, which
    repeats the same calls (the probe counted them twice). A call with no result is an error. A
    call of any kind that Anthropic's side answers is one too, and so is a kind of block that is not
    known: each is given its type as its name, so that it counts as another tool.
    """
    uses: dict[str, dict] = {}
    for row in rows:
        message = row.get("message")
        if row.get("type", "user") not in ("user", "assistant") or not isinstance(message, dict):
            continue
        content = message.get("content")
        for block in content if isinstance(content, list) else []:
            if not isinstance(block, dict):
                continue
            kind = str(block.get("type"))
            if kind not in BLOCKS and not kind.endswith("_tool_result"):
                name = f"{block.get('name')} ({kind})" if block.get("name") else kind
                uses.setdefault(str(block.get("id") or name), {
                    "name": name, "input": {}, "errored": False, "texts": [], "images": []})
            elif kind == "tool_use":
                uses.setdefault(str(block.get("id")), {
                    "name": str(block.get("name")), "input": block.get("input"),
                    "errored": True, "texts": [], "images": []})
            elif kind == "tool_result" and str(block.get("tool_use_id")) in uses:
                use, inner = uses[str(block["tool_use_id"])], block.get("content")
                use["errored"] = bool(block.get("is_error"))
                for part in inner if isinstance(inner, list) else [{"type": "text", "text": inner}]:
                    if part.get("type") == "text":
                        use["texts"].append(str(part.get("text") or ""))
                    elif part.get("type") == "image":
                        data = str((part.get("source") or {}).get("data") or "")
                        try:
                            use["images"].append(digest(base64.b64decode(data, validate=True)))
                        except (binascii.Error, ValueError):
                            use["images"].append("unreadable")
    return list(uses.values())


def offered(rows: list[dict]) -> list[str] | None:
    """Return the tools that Claude Code says it offered, or None where it does not say.

    The request record has every tool. Without it there is the shorter list that Claude Code keeps
    with an agent's prompt.
    """
    shapes = [row["shape"].get("tools") or [] for row in rows
              if row.get("type") == "api-request-shape" and isinstance(row.get("shape"), dict)]
    if shapes:
        return sorted({str(tool.get("name")) for shape in shapes for tool in shape})
    limits = [row["toolLimits"].get("tools") for row in rows
              if isinstance(row.get("toolLimits"), dict)]
    return sorted({str(name) for names in limits for name in names or []}) or None


def injected(rows: list[dict]) -> list[str]:
    """Name what the agent was given besides its prompt: instruction files, Git's status, and any
    other kind of attachment that is not known to say nothing of a study."""
    found = []
    for row in rows:
        given = row.get("attachment")
        if not isinstance(given, dict):
            continue
        kind = str(given.get("type"))
        if kind == "instructions":
            found += [str(f.get("path")) for f in given.get("files") or [] if isinstance(f, dict)]
        elif kind == "session_context":
            if "gitStatus" in (given.get("context") or {}):
                found.append("Git's status and latest commit titles")
        elif kind not in ORDINARY:
            found.append(kind)
    return found


def unsent(rows: list[dict]) -> int | None:
    """Count the results that Claude Code does not show it sent to the model as it stored them.

    It keeps a fingerprint of each message of each request. That is not documented, and was worked
    out from the probe's transcripts, so it can raise a question but never settle one. The last
    results have no later request, and are not counted. None: the transcript has no such record.
    """
    sent = {str(h) for row in rows if row.get("type") == "api-request"
            for h in row.get("tail") or []}
    if not sent:
        return None
    turns: list[list[dict]] = [[]]
    for row in rows:
        content = (row.get("message") or {}).get("content") if isinstance(
            row.get("message"), dict) else None
        if row.get("type") == "user" and isinstance(content, list):
            turns[-1] += content
        elif row.get("type") == "assistant" and turns[-1]:
            turns.append([])
    count = 0
    for turn in turns[:-1]:
        whole = json.dumps({"role": "user", "content": turn}, sort_keys=True,
                           separators=(",", ":"), ensure_ascii=False)
        if digest(whole.encode("utf-8")) not in sent:
            count += sum(block.get("type") == "tool_result" for block in turn)
    return count


def given_by(use: dict, files: dict[str, dict]) -> tuple[str, Any] | None:
    """Return what one matched call gave towards having read a file, if anything.

    ``(name, (start, end))`` in bytes for ``read``; ``(name, (page, pages))`` for a whole page.
    The server's own words are read, at the places where nothing from a file can stand: the last
    line of ``read``, and what follows the file's own name and sha256 in ``look``.
    """
    name = str(use["input"].get("path", "")).removeprefix("/review/")
    if use["errored"] or name not in files or not use["texts"]:
        return None
    if use["name"] == SERVER + "read":
        end = END_RE.fullmatch(use["texts"][0].rsplit("\n", 1)[-1])
        return (name, (int(end[1]), int(end[2]))) if end else None
    if use["name"] == SERVER + "look":
        start = f"[/review/{name}, sha256 {files[name]['sha256']}, page "
        page = PAGE_RE.match(use["texts"][0][len(start):]) if use["texts"][0].startswith(
            start) else None
        return (name, (int(page[1]), int(page[2]))) if page else None
    return None


def read_in_full(name: str, files: dict[str, dict], parts: list, pages: list) -> bool:
    """Say whether every byte of a file was returned, or every whole page of it was shown.

    The bytes of a PDF show nobody what is on its pages, so for one only the pages count.
    """
    if parts and not name.lower().endswith(".pdf"):
        reached = 0
        for start, end in sorted(parts):
            if start > reached:
                break
            reached = max(reached, end)
        if reached == files[name]["bytes"]:
            return True
    return bool(pages) and {p for p, _ in pages} == set(range(1, pages[0][1] + 1))


def match(root: Path, review: str, lines: list[str]) -> dict:
    """Match one agent's transcript to the server's record of one review.

    Returns:
        ``problems`` (any one makes the review inadmissible), ``questions`` (each is for a human
        to rule on), ``read`` (the files read in full), ``partly`` (those only begun),
        ``tools_offered``, ``injected``, ``calls`` (how many the server answered), and ``stopped``
        (how many Claude Code stopped before they reached the server).
    """
    rows, problems, questions = entries(lines), [], []
    said: dict[str, Any] = {"review": review, "problems": problems, "questions": questions,
                            "read": [], "partly": [],
                            "tools_offered": offered(rows), "injected": injected(rows),
                            "calls": 0, "stopped": 0}
    try:
        body = (root / f"{review}.json").read_bytes()
        files = json.loads(body)["files"] if digest(body) == review else None
    except (OSError, ValueError, KeyError):
        files = None
    if files is None:
        problems.append("the sealed list of files is missing, or has been changed")
        return said
    try:
        text = (root / f"{review}.log.jsonl").read_text(encoding="utf-8")
    except (OSError, ValueError):
        text = ""
    log = [row for row in entries(text.splitlines()) if {
        "server", "tool", "given", "failed", "text_sha256", "image_sha256"} <= row.keys()]
    if len(log) != len(text.splitlines()):
        problems.append("the server's record is damaged: a row of it cannot be read")
    if not text:
        problems.append("the server has no record of this review: its reviewer read nothing")
        return said
    said["record_sha256"] = digest(text.encode("utf-8"))
    if len({row["server"] for row in log}) != 1:
        problems.append("more than one server was asked for this review")
    parts: dict[str, list] = {}
    pages: dict[str, list] = {}
    left = list(log)
    for use in calls(rows):
        if use["name"] not in TOOLS:
            if use["name"] != ANSWER:
                problems.append(f"it used another tool: {use['name']}")
            continue
        seen = [digest(t.encode("utf-8", "backslashreplace")) for t in use["texts"]]
        row = next((r for r in left if SERVER + str(r["tool"]) == use["name"]
                    and r["given"] == use["input"] and set(r["text_sha256"]) <= set(seen)
                    and r["failed"] == use["errored"]), None)
        if row is None:
            if use["errored"]:
                said["stopped"] += 1
            else:
                problems.append(f"a result of {use['name']} is not the one the server gave")
            continue
        left.remove(row)
        said["calls"] += 1
        if row["image_sha256"] != use["images"]:  # so it does not count; it can be asked for again
            questions.append("a picture did not arrive as it was sent")
            continue
        what = given_by(use, files)
        if WRONG_RE.search(use["texts"][0] if use["name"] == SERVER + "look" else ""):
            questions.append(f"a page of {str(use['input'].get('path')).removeprefix('/review/')} "
                             f"was drawn with errors, so something on it may be missing")
        if what is not None:
            (parts if use["name"] == SERVER + "read" else pages).setdefault(
                what[0], []).append(what[1])
    if left:
        problems.append(f"the server answered {len(left)} call(s) for this review that are not in "
                        f"this reviewer's transcript")
    if said["tools_offered"] is None:
        problems.append("the transcript does not say which tools were offered")
    else:
        others = set(said["tools_offered"]) - TOOLS - NEVER_USED - {ANSWER}
        if others:
            problems.append(f"it was offered other tools: {', '.join(sorted(others))}")
    for name in sorted(parts.keys() | pages.keys()):
        whole = read_in_full(name, files, parts.get(name, []), pages.get(name, []))
        said["read" if whole else "partly"].append(name)
    if lost := unsent(rows):
        questions.append(f"Claude Code's own record does not show that {lost} result(s) were sent "
                         f"to the model as they were stored")
    said["problems"], said["questions"] = sorted(set(problems)), sorted(set(questions))
    return said


def identity(lines: list[str]) -> str | None:
    """Return the review that the agent was told to do, or None.

    Claude Code may relay the user's own request first and send the workflow's prompt as a second
    message, so everything said to the agent before its first reply is read. Nothing after that
    counts, and two different identities count as none.
    """
    named: set[str] = set()
    for row in entries(lines):
        message = row.get("message")
        if not isinstance(message, dict):
            continue
        if message.get("role") == "assistant":
            break
        told = message.get("content")
        if isinstance(told, list):
            told = "\n".join(str(p.get("text") or "") for p in told if isinstance(p, dict))
        named |= set(IDENTITY_RE.findall(str(told)))
    return named.pop() if len(named) == 1 else None


def verdict(declared: str, lines: list[str], root: Path | None = None) -> tuple[str, str]:
    """How a file that the reviewer declared was read, in the receipt gate's own words.

    The review is the one the reviewer's prompt names. Returns ``("read", "")`` only if the file
    was read in full by this transcript and the server's record together.
    """
    review = identity(lines)
    if review is None:
        return "missing", ""
    found = match((root or ROOT).expanduser(), review, lines)
    name = declared.removeprefix("/review/")
    if name in found["read"]:
        return "read", ""
    if name in found["partly"]:
        return "truncated", "the server's record shows only part of it given"
    return "missing", ""


if __name__ == "__main__":
    result = match(Path(sys.argv[1]).expanduser(), sys.argv[2],
                   Path(sys.argv[3]).read_text(encoding="utf-8").splitlines())
    print(json.dumps(result, indent=2, ensure_ascii=False))
    sys.exit(1 if result["problems"] else 0)
