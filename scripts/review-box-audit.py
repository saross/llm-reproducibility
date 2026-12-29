#!/usr/bin/env python3
"""What a boxed reviewer was really given, before it answered: the records matched to one another.

Design: ``wiki/planning/reviewer-readable-inputs-design.md``; the rule itself, in words, is in
``wiki/planning/what-counts-as-read.md``, and its numbers are given here. Four records are read:

- the sealed list, which the lane wrote, and the server's record of each call (``review-box.py``);
- the transcript, and the journal's one result for the reviewer, which Claude Code wrote.

A file counts as read only if the server's facts say that all of it was given, and Claude Code's
own records show each part in the request that produced the accepted answer. The two records have to
agree call for call, so a reviewer that never had its tools is found out, and so is a review that
two agents shared. Nothing here reads the text of an answer, or trusts what the reviewer says.

The receipt gate, ``reconcile-run.py``, and ``audit-run`` all use this module, so that they cannot
disagree. The gate runs before there is a journal, so it can only object.

Usage: python3 review-box-audit.py ROOT REVIEW TRANSCRIPT
"""

from __future__ import annotations

import base64
import binascii
import functools
import hashlib
import json
import re
import sys
from collections import Counter
from collections.abc import Callable, Iterator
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
#: A file that the prompt names with its sha256, as the workflow writes it.
PROMISED_RE = re.compile(r"/review/((?:paper|attempt)/[^\n]*?) \(sha256 ([0-9a-f]{64})\)")
#: The kinds of block that a conversation is known to be made of. Anything ending in `_tool_use`
#: is a call: the API records those that Anthropic's side answers, the advisor's too, as
#: `server_tool_use`.
BLOCKS = frozenset({"text", "thinking", "redacted_thinking", "tool_use", "tool_result", "image"})
#: Claude Code's note of where it saved a picture, which follows the picture (rule 3.3).
SAVED_RE = re.compile(
    r"\[Image: source: /[^\n\]]*/tool-results/mcp-review-box-blob-\d+-\w+\.png\]")
#: What Claude Code is known to give an agent besides its prompt, that says nothing of a study
#: (rule 7.2). None held a blinded word in October's four real reviewers.
#: Empty, `session_context` is what is left when Git's status is switched off; it passes if empty.
PASSES = frozenset({
    "environment", "model", "auto_mode", "auto_mode_rules", "date", "credential_org",
    "prompt_snapshot", "structured_output", "remote_session_change", "total_tokens_reminder"})
#: What it says to an agent of its answer: accepted, or not of the shape that was asked for.
OF_THE_ANSWER_RE = re.compile(
    r"Structured output provided successfully|Output does not match required schema: .*", re.DOTALL)
#: The lines that the push hook, and Claude Code when it saves a long text, put round instruments.
AROUND_RE = re.compile(
    r"|</?persisted-output>|</pushed-instrument>|\.\.\.|Preview \(first \w+\):"
    r"|Output too large \([\w.]+\)\. Full output saved to: /[^\n]*/tool-results/hook-[\w-]+"
    r"-additionalContext\.txt"
    r'|<pushed-instrument name="[\w. -]+" path="[\w./-]+" version="[\w.]+">')
PUSHED = ("The following canonical instrument files are injected at spawn (routing design §3.1). "
          "Treat them as the authoritative instrument text; verify each version line and quote "
          "each end-of-file Receipt-token in your output receipts.")


class Gone(Exception):
    """A record that was there is not there now, so nothing can be said (rule 8.2)."""


# --- Small helpers -------------------------------------------------------------------------------


def digest(data: bytes | str) -> str:
    """Return the sha256 of exact bytes, or of a text as the server fingerprints it."""
    return hashlib.sha256(data if isinstance(data, bytes)
                          else data.encode("utf-8", "backslashreplace")).hexdigest()


def canon(value: Any) -> str:
    """Return one text for one JSON value, whatever the order of its keys. ``true`` is not ``1``."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def words(value: Any) -> Iterator[str]:
    """Yield every string in a JSON value, so that no escape can hide a word from a search."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict | list):
        for item in value.values() if isinstance(value, dict) else value:
            yield from words(item)


def text_of(content: Any) -> str:
    """Return the words of a message or a result: its text, and every string of any other block."""
    parts = content if isinstance(content, list) else [content]
    return "\n".join(
        str(part["text"]) if isinstance(part, dict) and part.get("type") == "text"
        and "text" in part else "\n".join(words(part)) for part in parts)


def entries(lines: list[str] | tuple[str, ...]) -> list[dict]:
    """Return the rows of a record that can be read."""
    found = []
    for line in lines:
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(row, dict):
            found.append(row)
    return found


# --- The transcript ------------------------------------------------------------------------------


def content_of(row: dict) -> Any:
    """Return what a row of the conversation says, or None for a row of any other kind.

    Claude Code also keeps a record of each request, which repeats the same calls (the probe
    counted them twice), so only the conversation's own rows are read here.
    """
    message = row.get("message")
    if row.get("type", "user") not in ("user", "assistant") or not isinstance(message, dict):
        return None
    return message.get("content")


def replies(rows: list[dict]) -> dict[str, int]:
    """Return where each of the model's replies begins: ``{message id: its first row}``.

    One reply is stored as several rows, and the result of its first call often stands between
    them. So "before the answer" has to mean before its first row (rule 2.1).
    """
    found: dict[str, int] = {}
    for at, row in enumerate(rows):
        if content_of(row) is not None and row["message"].get("role") == "assistant":
            found.setdefault(str(row["message"].get("id") or f"row {at}"), at)
    return found


def calls(rows: list[dict]) -> list[dict]:
    """Return each tool call: ``{id, name, input, reply, request, results: [(errored, content)]}``.

    A call of any kind that Anthropic's side answers is one, and so is a kind of block that is not
    known: each has its type in its name, so that it counts as another tool.
    """
    uses: dict[str, dict] = {}
    for at, row in enumerate(rows):
        content = content_of(row)
        for block in content if isinstance(content, list) else []:
            if not isinstance(block, dict):
                continue
            kind, name = str(block.get("type")), str(block.get("name"))
            if kind == "tool_result" and str(block.get("tool_use_id")) in uses:
                uses[str(block["tool_use_id"])]["results"].append(
                    (bool(block.get("is_error")), block.get("content")))
            elif kind == "tool_use" or (kind not in BLOCKS and not kind.endswith("_tool_result")):
                if kind != "tool_use":
                    name = f"{name} ({kind})" if block.get("name") else kind
                uses.setdefault(str(block.get("id") or name), {
                    "id": str(block.get("id")), "name": name, "input": block.get("input"),
                    "reply": str(row["message"].get("id") or f"row {at}"),
                    "request": row.get("requestRef"), "results": []})
    return list(uses.values())


def fingerprint(message: dict) -> str:
    """Return the name that Claude Code gives a message in its record of requests."""
    return digest(canon(message))


def sent(rows: list[dict], uses: list[dict], request: Any) -> tuple[dict[str, Any], int] | None:
    """Put together again one request, from Claude Code's own record of it (rule 2.2).

    Each request names an earlier one, says how many of its messages it keeps, and adds others, all
    by fingerprint. A message is kept whole in the record, or is a reply, or the results of one, as
    the transcript has them.

    Returns:
        The results in it, ``{call: content as sent}``, and how many of its messages could not be
        identified. None: the request is not on record, or not all that it rests on.
    """
    asked = {row.get("id"): row for row in rows if row.get("type") == "api-request"}
    chain: list[dict] = []
    while request is not None:
        if request not in asked or asked[request] in chain:
            return None
        chain.append(asked[request])
        request = asked[request].get("base")
    messages: list[str] = []
    for row in reversed(chain):
        kept = int(row.get("keep") or 0)
        if kept > len(messages):
            return None
        messages = messages[:kept] + list(row.get("tail") or [])
    known = {fingerprint(row["message"]): row["message"].get("content") for row in rows
             if row.get("type") == "api-request-blob" and isinstance(row.get("message"), dict)}
    reply_of = {use["id"]: use["reply"] for use in uses}
    groups: dict[tuple, list] = {}
    last = None  # the reply that the latest results answer
    for row in rows:
        content = content_of(row)
        if not isinstance(content, list):
            continue
        role = str(row["message"].get("role"))
        if role == "assistant":
            group = (role, row["message"].get("id"))
        else:
            answers = [reply_of.get(str(b.get("tool_use_id"))) for b in content
                       if isinstance(b, dict) and b.get("type") == "tool_result"]
            last = answers[0] if answers else last
            group = (role, last)
        # Named as it stands after each row, since what comes later may be a message of its own.
        groups[group] = [*groups.get(group, []), *content]
        known[fingerprint({"role": role, "content": groups[group]})] = groups[group]
    results = {str(block.get("tool_use_id")): block.get("content")
               for name in messages if isinstance(known.get(name), list)
               for block in known[name]
               if isinstance(block, dict) and block.get("type") == "tool_result"}
    return results, sum(name not in known for name in messages)


def blocks(content: Any) -> list[list[str]]:
    """Return each block of a result as its kind and sha256, as the server records them."""
    found: list[list[str]] = []
    after_picture = False
    for part in content if isinstance(content, list) else [{"type": "text", "text": content}]:
        kind = str(part.get("type")) if isinstance(part, dict) else "unknown"
        if kind == "text":
            text = str(part.get("text"))
            if not (after_picture and SAVED_RE.fullmatch(text)):
                found.append(["text", digest(text)])
        elif kind == "image":
            try:
                data = base64.b64decode(str((part.get("source") or {}).get("data")), validate=True)
                found.append(["image", digest(data)])
            except (binascii.Error, ValueError):
                found.append(["image", "unreadable"])
        else:
            found.append([kind, digest(canon(part))])
        after_picture = kind == "image"
    return found


def offered(rows: list[dict]) -> list[str] | None:
    """Return every tool that Claude Code says it offered in any request, or None if it does not
    say. Without the record of requests there is the shorter list kept with an agent's prompt."""
    shapes = [row["shape"].get("tools") or [] for row in rows
              if row.get("type") == "api-request-shape" and isinstance(row.get("shape"), dict)]
    if shapes:
        return sorted({str(tool.get("name")) for shape in shapes for tool in shape})
    limits = [row["toolLimits"].get("tools") for row in rows
              if isinstance(row.get("toolLimits"), dict)]
    return sorted({str(name) for names in limits for name in names or []}) or None


def told(rows: list[dict]) -> str:
    """Return everything said to the agent before its first reply: Claude Code may relay the
    user's own request first, and send the workflow's prompt as a second message."""
    said = []
    for row in rows:
        content = content_of(row)
        if content is not None and row["message"].get("role") == "assistant":
            break
        if content is not None:
            said.append(text_of(content))
    return "\n".join(said)


def identity(lines: list[str] | tuple[str, ...]) -> str | None:
    """Return the review that the agent was told to do, or None. Two different ones are none."""
    named = set(IDENTITY_RE.findall(told(entries(lines))))
    return named.pop() if len(named) == 1 else None


# --- What else it was given ----------------------------------------------------------------------


def only_instruments(texts: list[str], instruments: list[str]) -> bool:
    """Say whether a pushed text is the sealed instruments, or the start of them, and no more.

    Claude Code saves a long push to a file and gives only its start, which may end within a line.
    """
    lines = [line for text in texts for line in text.split("\n")]
    return bool(instruments) and any(lines) and all(
        AROUND_RE.fullmatch(line) or line == PUSHED or any(i.startswith(line) for i in instruments)
        for line in lines)


def others(rows: list[dict], uses: list[dict], stopped: list[dict],
           instruments: list[str]) -> list[dict]:
    """List all that the transcript shows the agent was given, but for the server's answers.

    Returns:
        ``{kind, row, passes, text}`` for each: ``row`` is its place in the transcript, counted
        from 1; ``passes`` says that it needs no ruling (rules 7.1 and 7.2).
    """
    found = [{"kind": "the prompt", "row": 1, "passes": True, "text": told(rows)}]
    row_of: dict[str, int] = {}
    begun = False
    for at, row in enumerate(rows, 1):
        given, content = row.get("attachment"), content_of(row)
        if isinstance(given, dict):
            kind, texts = str(given.get("type")), list(words(given.get("content")))
            passes = kind in PASSES or (kind == "hook_success" and not any(texts)) or (
                kind == "session_context" and not given.get("context"))
            text = "\n".join(texts if kind == "hook_success" else words(given))
            if kind == "hook_additional_context" and only_instruments(texts, instruments):
                passes = True  # and what Claude Code put round them names a file of its own
                kept = (x for x in "\n".join(texts).split("\n") if not AROUND_RE.fullmatch(x))
                rest = words({key: value for key, value in given.items() if key != "content"})
                text = "\n".join([*kept, *rest])
            found.append({"kind": kind, "row": at, "passes": passes, "text": text})
        if content is None:
            continue
        if row["message"].get("role") == "assistant":
            begun = True
            continue
        parts = content if isinstance(content, list) else [content]
        row_of |= {str(p.get("tool_use_id")): at for p in parts if isinstance(p, dict)}
        midway = [p for p in parts if not isinstance(p, dict) or p.get("type") != "tool_result"]
        if begun and midway:
            found.append({"kind": "a message on the way", "row": at, "passes": False,
                          "text": text_of(midway)})
    for use in uses:
        text = "\n".join(text_of(content) for _, content in use["results"])
        if use["name"] == ANSWER:
            found.append({"kind": "a word on its answer", "row": row_of.get(use["id"], 0),
                          "passes": not text or bool(OF_THE_ANSWER_RE.fullmatch(text)),
                          "text": text})
        elif use in stopped and text:
            found.append({"kind": "a call that Claude Code stopped", "passes": False,
                          "row": row_of.get(use["id"], 0), "text": text})
    return found


# --- The match -----------------------------------------------------------------------------------


def read_in_full(name: str, entry: dict, gave: list[dict]) -> bool:
    """Say whether a file was given whole, by what the server says that each call gave (rule 5)."""
    facts = [f for f in gave if f.get("file") == name and f.get("sha256") == entry["sha256"]]
    if entry["kind"] == "text":
        reached, parts = 0, sorted((f["from"], f["to"]) for f in facts if "from" in f)
        for start, end in parts:
            if start > reached:
                break
            reached = max(reached, end)
        return bool(parts) and reached == entry["bytes"]
    if entry["kind"] in ("pdf", "picture"):
        looks = [f for f in facts if "page" in f]
        shown = {f["page"] for f in looks if f["whole"] is True and f["large_enough"] is True}
        counts = {f["pages"] for f in looks}
        return len(counts) == 1 and bool(shown) and shown == set(range(1, max(counts) + 1))
    return False


def sealed(root: Path, review: str) -> dict[str, dict]:
    """Return the sealed list of one review: ``{name in the box: its entry}``.

    Raises:
        Gone: when it is not there, or is not what the review's identity says it is.
    """
    try:
        body = (root / f"{review}.json").read_bytes()
    except OSError:
        raise Gone(f"the sealed list of review {review[:12]} is not in {root}") from None
    if digest(body) != review:
        raise Gone(f"the sealed list of review {review[:12]} has been changed")
    return json.loads(body)["files"]


def first_audit(root: Path, review: str) -> dict:
    """Return the fingerprints that the first audit of a review wrote down, or nothing."""
    try:
        return json.loads((root / f"{review}.first-audit.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}


def hold_to_first_audit(root: Path, review: str, now: dict[str, str]) -> list[str]:
    """Write the records' fingerprints down, once, or say which has changed since (rule 8.1)."""
    try:
        with (root / f"{review}.first-audit.json").open("x", encoding="utf-8") as stream:
            stream.write(json.dumps(now, indent=1, sort_keys=True))
        return []
    except FileExistsError:
        first = first_audit(root, review)
    return [f"{what} has changed since the first audit of this review"
            for what in sorted(now.keys() | first.keys()) if first.get(what) != now.get(what)]


def match(root: Path, review: str, lines: list[str] | tuple[str, ...],
          results: list | None = None, tells: Callable[[str], list[str]] | None = None) -> dict:
    """Match one agent's transcript to the server's record of one review.

    Args:
        root: Where reviews are sealed.
        review: The review's identity.
        lines: The transcript.
        results: Every result that the journal has for this agent. None where there is no journal
            yet (the receipt gate); then the answer is not compared, and nothing is written down.
        tells: Names what a text tells that a blinded reviewer should not know.

    Returns:
        ``problems`` (any one makes the review inadmissible), ``questions`` (each is for a human
        to rule on), ``read`` (the files read in full), ``opened`` (those opened at all by `read`
        or `look`), ``promised`` (each file that the prompt names with a sha256), ``tools_offered``,
        ``models``, ``given`` (how many of each kind of other thing), ``calls`` (how many the server
        answered), ``stopped`` (how many never reached it), and ``records`` (their fingerprints).

    Raises:
        Gone: when the sealed list, or a record that an earlier audit saw, is not there.
    """
    files = sealed(root, review)
    try:
        text = (root / f"{review}.log.jsonl").read_text(encoding="utf-8")
    except FileNotFoundError:
        text = ""
        if first_audit(root, review).get("the server's record") not in (None, digest("")):
            raise Gone(f"the server's record of review {review[:12]} is not in {root}") from None
    rows, problems, questions = entries(lines), [], []
    if len(rows) != len(lines):
        problems.append("the transcript is damaged: a row of it cannot be read")
    uses, starts = calls(rows), replies(rows)

    # Rule 1: the one accepted answer, which the workflow received.
    answers = [use for use in uses if use["name"] == ANSWER]
    accepted = [use for use in answers if len(use["results"]) == 1 and not use["results"][0][0]]
    unclear = [use for use in answers if len(use["results"]) != 1]
    answer = accepted[0] if len(accepted) == 1 and not unclear else None
    if answer is None:
        problems.append(f"it is not clear which answer was accepted: {len(accepted)} were, and "
                        f"{len(unclear)} have no one result")
    if results is not None and (len(results) != 1 or answer is None
                                or canon(results[0]) != canon(answer["input"])):
        problems.append(f"the journal does not have this answer: it has {len(results)} result(s) "
                        f"for the reviewer" + (", and it is another" if len(results) == 1 else ""))

    # Rule 2: what was in front of the model when it wrote that answer.
    before = sent(rows, uses, answer["request"]) if answer and answer["request"] else None
    if answer and before is None:
        problems.append("Claude Code's record does not show the request that the answer came from, "
                        "so nothing is shown to have been read")
    in_front, unknown = before or ({}, 0)
    if unknown:
        questions.append(f"{unknown} message(s) in the request behind the answer could not be "
                         f"identified")

    # Rule 3: the server's record and the transcript agree, call for call.
    log = entries(text.splitlines())
    if len(log) != len(text.splitlines()) or any(not {
            "tool", "given", "failed", "blocks", "gave"} <= row.keys() for row in log[1:]):
        problems.append("the server's record is damaged: a row of it cannot be read")
        log = []
    elif not log:
        problems.append("the server has no record of this review: its reviewer read nothing")
    elif log[0].get("opened") != review or log[0].get("files") != len(files):
        problems.append("the server's record does not show that the files were frozen")
    if len({row.get("server") for row in log}) > 1:
        problems.append("more than one server was asked for this review")
    left: Counter[str] = Counter()
    facts: dict[str, dict] = {}
    for row in log[1:]:
        key = canon([SERVER + str(row["tool"]), row["given"], row["failed"], row["blocks"]])
        left[key] += 1
        facts[key] = row["gave"]
    answered, stopped, extra, gave = 0, [], 0, []
    for use in uses:
        if use["name"] not in TOOLS:
            if use["name"] != ANSWER:
                problems.append(f"it used another tool: {use['name']}")
            continue
        errored, content = use["results"][0] if len(use["results"]) == 1 else (True, None)
        key = canon([use["name"], use["input"], errored, blocks(content)])
        if len(use["results"]) == 1 and left[key]:
            left[key] -= 1
            answered += 1
            if answer and starts[use["reply"]] < starts[answer["reply"]] and (
                    canon(in_front.get(use["id"])) == canon(content)):
                gave.append(facts[key])
        elif errored and len(use["results"]) < 2:
            stopped.append(use)
        else:
            extra += 1
    if extra or left.total():
        problems.append(
            f"calls that are not accounted for: {left.total()} that the server answered are not in "
            f"this transcript as it answered them, and {extra} in this transcript are not in its "
            f"record")

    # Rules 4 and 5: what was read, by the server's facts alone.
    gave = [f for f in gave if f.get("file") in files]
    for name, page in sorted({(f["file"], f["page"]) for f in gave if f.get("complaint")}):
        questions.append(f"page {page} of {name} was drawn with errors, so something on it may be "
                         f"missing")

    # Rule 7: everything else.
    allowed = {name for name in files if name.startswith("instruments/")}
    instruments: list[str] = []
    for name in sorted(allowed):
        source = Path(files[name]["source"])
        data = source.read_bytes() if source.is_file() else b""
        if digest(data) == files[name]["sha256"]:
            instruments += data.decode("utf-8").split("\n")
    # One question for all of it, so that a person looks once. What came after the answer, such as
    # the receipt gate's own words, told the reviewer nothing before it.
    end = starts[answer["reply"]] + 1 if answer else len(rows)
    given = others(rows, uses, stopped, instruments)
    listed = []
    for item in given:
        hits = tells(item["text"]) if tells else []
        if item["row"] <= end and (hits or not item["passes"]):
            size = len(item["text"].encode("utf-8", "backslashreplace"))
            listed.append(((not hits, item["row"]), (
                f"{item['kind']}, {size} bytes at row {item['row']}, "
                f"sha256 {digest(item['text'])[:16]}"
                + (f", WHICH MENTIONS {', '.join(hits)}" if hits else ""))))
    if listed:
        questions.append(f"the reviewer was given {len(listed)} other thing(s) before its answer; "
                         f"look at each in its transcript: "
                         + "; ".join(text for _, text in sorted(listed)))
    tools = offered(rows)
    if tools is None:
        problems.append("the transcript does not say which tools were offered")
    elif set(tools) - TOOLS - NEVER_USED - {ANSWER}:
        problems.append("it was offered other tools: " + ", ".join(
            sorted(set(tools) - TOOLS - NEVER_USED - {ANSWER})))
    promised = dict(PROMISED_RE.findall(told(rows)))
    for name, sha256 in sorted(promised.items()):
        if (files.get(name) or {}).get("sha256") != sha256:
            problems.append(f"the prompt names another {name} than was sealed")

    records = {"the server's record": digest(text), "the transcript": digest("\n".join(lines))}
    if results is not None and len(results) == 1:
        records["the journal's result"] = digest(canon(results[0]))
        problems += hold_to_first_audit(root, review, records)
    models = {row["message"].get("model") for row in rows if content_of(row) is not None
              and row["message"].get("role") == "assistant"} - {None, "<synthetic>"}
    return {"review": review, "problems": sorted(set(problems)),
            "questions": sorted(set(questions), key=lambda q: ("MENTIONS" not in q, q)),
            "read": [n for n in sorted(files) if read_in_full(n, files[n], gave)],
            "opened": sorted({f["file"] for f in gave}), "promised": promised,
            "tools_offered": tools, "models": sorted(models),
            "given": dict(sorted(Counter(item["kind"] for item in given).items())),
            "calls": answered, "stopped": len(stopped), "records": records}


@functools.lru_cache(maxsize=4)
def seen_by_the_gate(lines: tuple[str, ...], root: Path) -> dict | None:
    """Match a transcript once for all the files that its answer declares."""
    review = identity(lines)
    return match(root, review, lines) if review else None


def verdict(declared: str, lines: list[str], root: Path | None = None) -> tuple[str, str]:
    """How a file that the reviewer declared was read, in the receipt gate's own words.

    The review is the one the reviewer's prompt names. Returns ``("read", "")`` only if the file
    was read in full, by all the records together.
    """
    found = seen_by_the_gate(tuple(lines), (root or ROOT).expanduser())
    name = declared.removeprefix("/review/")
    if found and name in found["read"]:
        return "read", ""
    if found and name in found["opened"]:
        return "truncated", "the server's record shows only part of it given"
    return "missing", ""


if __name__ == "__main__":
    result = match(Path(sys.argv[1]).expanduser(), sys.argv[2],
                   Path(sys.argv[3]).read_text(encoding="utf-8").splitlines())
    print(json.dumps(result, indent=2, ensure_ascii=False))
    sys.exit(1 if result["problems"] else 0)
