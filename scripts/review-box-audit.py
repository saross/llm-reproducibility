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
    repeats the same calls (the probe counted them twice). A call with no result is an error.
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
            if block.get("type") == "tool_use":
                uses.setdefault(str(block.get("id")), {
                    "name": str(block.get("name")), "input": block.get("input"),
                    "errored": True, "texts": [], "images": []})
            elif block.get("type") == "tool_result" and str(block.get("tool_use_id")) in uses:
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
    """Return the tools that Claude Code says it offered, or None where it does not say."""
    shapes = [row["shape"] for row in rows
              if row.get("type") == "api-request-shape" and isinstance(row.get("shape"), dict)]
    if not shapes:
        return None
    return sorted({str(tool.get("name")) for shape in shapes for tool in shape.get("tools") or []})


def injected(rows: list[dict]) -> list[str]:
    """Name what the agent was given besides its prompt: instruction files, and Git's status."""
    found = []
    for row in rows:
        given = row.get("attachment")
        if not isinstance(given, dict):
            continue
        if given.get("type") == "instructions":
            found += [str(f.get("path")) for f in given.get("files") or [] if isinstance(f, dict)]
        if given.get("type") == "session_context" and "gitStatus" in (given.get("context") or {}):
            found.append("Git's status and latest commit titles")
    return found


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
    """Say whether every byte of a file was returned, or every whole page of it was shown."""
    if parts:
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
        ``problems`` (any one makes the review inadmissible), ``read`` (the files read in full),
        ``partly`` (those only begun), ``tools_offered`` (None where the transcript does not say),
        ``injected``, ``calls`` (how many the server answered), and ``stopped`` (how many Claude
        Code stopped before they reached the server).
    """
    rows, problems = entries(lines), []
    said: dict[str, Any] = {"review": review, "problems": problems, "read": [], "partly": [],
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
        log = [json.loads(row) for row in text.splitlines()]
    except (OSError, ValueError):
        log = []
    if not log:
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
        if row["image_sha256"] != use["images"]:
            problems.append("a picture did not arrive as it was sent")
            continue
        what = given_by(use, files)
        if what is not None:
            (parts if use["name"] == SERVER + "read" else pages).setdefault(
                what[0], []).append(what[1])
    if left:
        problems.append(f"the server answered {len(left)} call(s) for this review that are not in "
                        f"this reviewer's transcript")
    if said["tools_offered"] is not None:
        others = set(said["tools_offered"]) - TOOLS - NEVER_USED - {ANSWER}
        if others:
            problems.append(f"it was offered other tools: {', '.join(sorted(others))}")
    for name in sorted(parts.keys() | pages.keys()):
        whole = read_in_full(name, files, parts.get(name, []), pages.get(name, []))
        said["read" if whole else "partly"].append(name)
    said["problems"] = sorted(set(problems))
    return said


def identity(lines: list[str]) -> str | None:
    """Return the review that the agent's first message names, or None."""
    for row in entries(lines):
        message = row.get("message")
        if isinstance(message, dict) and message.get("role") == "user":
            told = message.get("content")
            if isinstance(told, list):
                told = "\n".join(str(p.get("text") or "") for p in told if isinstance(p, dict))
            named = IDENTITY_RE.search(str(told))
            return named[1] if named else None
    return None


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
