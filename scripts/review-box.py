#!/usr/bin/env python3
"""The only way a boxed reviewer can reach its material (PROTOTYPE, 2026-12-24).

Design: ``wiki/planning/reviewer-readable-inputs-design.md``. A reviewer started with this
server's tools and no others can read the files on one fixed list, and nothing else.

Two commands::

    review-box.py seal --root DIR --add NAME=PATH [--add ...] [--withheld PATH ...]
    review-box.py serve --root DIR

``seal`` writes the list (a manifest: each file's name in the box, source, size, and sha256) and
prints its identity, which is the manifest's own sha256. ``serve`` speaks the Model Context
Protocol (MCP) over standard input and output. Each call names a review by that identity.

How the boundary holds:

- **Frozen bytes.** On a review's first call every listed file is copied to a private folder and
  its sha256 checked as it is copied. Any difference refuses the whole review. Later changes to
  the sources change nothing.
- **Commands run in ``bwrap``** with that folder read-only at ``/review``, the system's own
  programs, an empty ``/tmp``, no network, and no home folder; and under a memory, process, time,
  and output limit. If any part of that cannot be set up the call fails. There is no other way to
  run it.
- **Nothing in a command's output is ever used as a path.** Longer output is kept by the server,
  under the number of the call that made it, for that review alone.
- **Each call is logged** outside the box with the sha256 of the text that was returned, so that
  an audit can match the log to the transcript. Only ``read`` and ``look`` count towards having
  read a file: a command's output never does.

Standard library only, so that nothing has to be installed for the server to start.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import secrets
import signal
import stat
import struct
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any

VERSION = "0.1.0"
PROTOCOLS = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
NAME = re.compile(r"[\w.&+()@,=-]+(?: [\w.&+()@,=-]+)*")
#: Characters of text in one answer. Claude Code saves a longer result to a file unless the tool
#: declares more; the tools below declare ``DECLARED``.
PAGE, DECLARED = 40_000, 200_000
KEPT_OUTPUT = 4_000_000  # bytes of one command's output that can be paged through
FILE_LIMIT = 64_000_000  # bytes that a command may write to any one file, its output included
SECONDS, MEMORY, TASKS = 60, "2G", 128
LONG_SIDE, MOST_DPI = 1_500, 600  # pixels on a picture's longer side; dots per inch at most
PICTURES = {".png", ".jpg", ".jpeg"}
#: Listed files under this name are also put where the box's own Python looks for added modules.
LIBRARY = "library"
MODULES = f"/usr/local/lib/python{sys.version_info[0]}.{sys.version_info[1]}/dist-packages"


class Refused(Exception):
    """A call that cannot be answered. The text goes to the reviewer."""


# --- The list of files -------------------------------------------------------------------------


def digest(data: bytes) -> str:
    """Return the sha256 of exact bytes."""
    return hashlib.sha256(data).hexdigest()


def plain_files(name: str, source: Path) -> list[tuple[str, Path]]:
    """Return each file under ``source`` with its name in the box; refuse anything unusual."""
    if source.is_symlink() or source.resolve() != source:
        raise Refused(f"{source} is, or is reached through, a link")
    if source.is_file():
        return [(name, source)]
    if not source.is_dir():
        raise Refused(f"{source} is not a file or a folder")
    found = []
    for path in sorted(source.rglob("*")):
        if path.is_symlink():
            raise Refused(f"{path} is a link")
        if path.is_file():
            found.append((f"{name}/{path.relative_to(source).as_posix()}", path))
        elif not path.is_dir():
            raise Refused(f"{path} is neither a file nor a folder")
    return found


def seal(root: Path, added: list[tuple[str, Path]], withheld: list[Path]) -> str:
    """Write one review's manifest and return its identity.

    A file is refused if it has the same content as a withheld one, unless both are empty. That
    also covers the withheld file itself, and a hard link to it.
    """
    barred = {digest(p.read_bytes()) for w in withheld for _, p in plain_files("withheld", w)}
    barred.discard(digest(b""))
    files: dict[str, dict] = {}
    for name, path in [item for n, p in added for item in plain_files(n, p)]:
        if any(part in ("", ".", "..") for part in name.split("/")) or not all(
            NAME.fullmatch(part) for part in PurePosixPath(name).parts
        ):
            raise Refused(f"{name!r} cannot be a name in the box")
        if name in files:
            raise Refused(f"{name} is listed twice")
        data = path.read_bytes()
        if digest(data) in barred:
            raise Refused(f"{name} is a withheld file, or a copy of one")
        files[name] = {"source": str(path), "bytes": len(data), "sha256": digest(data),
                       "modified": int(path.stat().st_mtime)}
    if not files:
        raise Refused("the list is empty")
    body = json.dumps(
        {"box": VERSION, "nonce": secrets.token_hex(16), "files": files}, indent=1, sort_keys=True
    ).encode()
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    review = digest(body)
    with (root / f"{review}.json").open("xb") as stream:
        stream.write(body)
    return review


# --- One review ----------------------------------------------------------------------------------


@dataclass
class Review:
    """One reviewer's frozen files, and what it has been given."""

    review: str
    files: dict[str, dict]
    folder: Path
    log: Path
    calls: int = 0
    outputs: dict[int, bytes] = field(default_factory=dict)
    given: dict[str, list[tuple[int, int]]] = field(default_factory=dict)
    seen: dict[str, set[int]] = field(default_factory=dict)
    pages: dict[str, list[tuple[float, float]]] = field(default_factory=dict)


def freeze(root: Path, review: str, folder: Path) -> Review:
    """Copy one review's files to a private folder, checking each against the manifest."""
    if not re.fullmatch(r"[0-9a-f]{64}", review):
        raise Refused("that is not the identity of a review")
    try:
        body = (root / f"{review}.json").read_bytes()
    except OSError:
        raise Refused("there is no such review") from None
    if digest(body) != review:
        raise Refused("the list of files has been changed. Nothing can be read. Escalate")
    files = json.loads(body)["files"]
    for name, entry in files.items():
        try:
            descriptor = os.open(entry["source"], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            with os.fdopen(descriptor, "rb") as stream:
                regular = stat.S_ISREG(os.fstat(stream.fileno()).st_mode)
                data = stream.read(entry["bytes"] + 1) if regular else b""
        except OSError:
            data = b""
        if len(data) != entry["bytes"] or digest(data) != entry["sha256"]:
            raise Refused(f"{name} is missing or has changed. Nothing can be read. Escalate")
        target = folder / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        os.utime(target, (entry["modified"], entry["modified"]))
    return Review(review, files, folder, root / f"{review}.log.jsonl")


# --- The box ---------------------------------------------------------------------------------------


def boxed(folder: Path, command: list[str]) -> list[str]:
    """Return the full command that runs ``command`` in the box."""
    limits = [
        "/usr/bin/systemd-run", "--user", "--scope", "--quiet", "--collect",
        "-p", f"MemoryMax={MEMORY}", "-p", "MemorySwapMax=0", "-p", f"TasksMax={TASKS}",
        "/usr/bin/prlimit", f"--fsize={FILE_LIMIT}", "--core=0", "--",
    ]  # fmt: skip
    walls = [
        "/usr/bin/bwrap", "--unshare-all", "--unshare-user", "--disable-userns", "--die-with-parent",
        "--new-session", "--cap-drop", "ALL", "--hostname", "box", "--clearenv",
        "--setenv", "PATH", "/usr/bin", "--setenv", "HOME", "/tmp",
        "--setenv", "LANG", "C.UTF-8", "--setenv", "PYTHONDONTWRITEBYTECODE", "1",
        "--ro-bind", "/usr", "/usr", "--tmpfs", "/usr/local", "--tmpfs", "/usr/src",
        "--symlink", "usr/bin", "/bin", "--symlink", "usr/lib", "/lib",
        "--symlink", "usr/lib64", "/lib64",
        "--ro-bind", "/etc/alternatives", "/etc/alternatives",
        "--ro-bind", "/etc/ld.so.cache", "/etc/ld.so.cache",
        "--ro-bind", "/etc/fonts", "/etc/fonts",
        "--proc", "/proc", "--dev", "/dev", "--size", "268435456", "--tmpfs", "/tmp",
        "--ro-bind", str(folder), "/review",
    ]  # fmt: skip
    if (folder / LIBRARY).is_dir():
        walls += ["--ro-bind", str(folder / LIBRARY), MODULES]
    return [*limits, *walls, "--remount-ro", "/", "--chdir", "/review", "--", *command]


def in_the_box(folder: Path, command: list[str], merge: bool) -> tuple[int, bytes, bytes]:
    """Run one command in the box and return its status, output, and errors."""
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        try:
            process = subprocess.Popen(
                boxed(folder, command),
                stdin=subprocess.DEVNULL,
                stdout=out,
                stderr=out if merge else err,
                start_new_session=True,
            )
        except OSError as error:
            raise Refused(f"the box could not be started ({error.strerror})") from None
        try:
            status = process.wait(SECONDS)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait()
            raise Refused(f"stopped after {SECONDS} seconds") from None
        out.seek(0)
        err.seek(0)
        return status, out.read(KEPT_OUTPUT + 1), err.read(2_000)


def self_test() -> None:
    """Refuse to serve unless the box works and shows nothing of the host's home or network."""
    probe = (
        "set -e; test -z \"$(ls -A /home /root /mnt /opt /var /run 2>/dev/null)\"; "
        "test \"$(ls /sys/class/net 2>/dev/null)\" = ''; "
        "test \"$(tail -n +3 /proc/net/dev | grep -vc ' lo:' || true)\" = 0; "
        "test \"$(cat /review/probe)\" = here; ! touch /review/x 2>/dev/null; echo sound"
    )
    with tempfile.TemporaryDirectory() as place:
        (Path(place) / "probe").write_text("here")
        status, out, _ = in_the_box(Path(place), ["/usr/bin/bash", "-c", probe], merge=True)
    if status != 0 or out != b"sound\n":
        raise Refused(f"the box is not sound: {out[:300].decode('utf-8', 'replace')}")


# --- What a reviewer can ask for -------------------------------------------------------------------


Content = list[dict[str, Any]]


def page_of(data: bytes, offset: int) -> tuple[str, int]:
    """Return the text from ``offset`` on, as much as fits, and where it ends.

    A character is never split. Bytes that are not UTF-8 are shown as ``\\xNN``.
    """
    end = full = min(offset + PAGE, len(data))
    while full < len(data) and end > full - 3 and data[end] & 0xC0 == 0x80:
        end -= 1
    if end < len(data) and data[end] & 0xC0 == 0x80:  # not UTF-8: no character is that long
        end = full
    return data[offset:end].decode("utf-8", "backslashreplace"), end


class Tools:
    """The four tools, and the reviews that are open."""

    def __init__(self, root: Path, store: Path) -> None:
        self.root, self.store = root, store
        self.open: dict[str, Review] = {}

    def _review(self, review: str) -> Review:
        """Return an open review, freezing its files on the first call."""
        if review not in self.open:
            folder = Path(tempfile.mkdtemp(dir=self.store))
            self.open[review] = freeze(self.root, review, folder)
        return self.open[review]

    @staticmethod
    def _entry(found: Review, path: str) -> tuple[str, dict]:
        """Return a listed file by its name in the box. No other name is ever looked up."""
        name = path.removeprefix("/review/")
        if name not in found.files:
            raise Refused(f"{path} is not one of your files. `run` with `find /review` lists them")
        return name, found.files[name]

    def run(self, review: str, command: str) -> Content:
        """Run one shell command in the box."""
        found = self._review(review)
        status, out, _ = in_the_box(found.folder, ["/usr/bin/bash", "-c", command], merge=True)
        cut = len(out) > KEPT_OUTPUT
        number, out = found.calls, out[:KEPT_OUTPUT]
        found.outputs[number] = out
        head = f"[call {number}: exit status {status}; {len(out)} bytes"
        head += "; THE REST WAS DISCARDED]" if cut else "]"
        return self._part(head, out, 0, f"`more` with call {number}")

    def more(self, review: str, call: int, offset: int) -> Content:
        """Return a later part of an earlier command's output."""
        found = self._review(review)
        if call not in found.outputs:
            raise Refused(f"call {call} is not a command of yours")
        out = found.outputs[call]
        return self._part(f"[call {call}, continued]", out, offset, f"`more` with call {call}")

    def read(self, review: str, path: str, offset: int = 0) -> Content:
        """Return a listed file's text from ``offset`` on, and count it as given."""
        found = self._review(review)
        name, entry = self._entry(found, path)
        data = (found.folder / name).read_bytes()
        head = f"[/review/{name}: {len(data)} bytes, sha256 {entry['sha256']}]"
        part = self._part(head, data, offset, f"`read` /review/{name}")
        _, end = page_of(data, offset)
        found.given.setdefault(name, []).append((offset, end))
        return part

    @staticmethod
    def _part(head: str, data: bytes, offset: int, how: str) -> Content:
        """Return one page of text, and say plainly whether any is left."""
        if not 0 <= offset <= len(data):
            raise Refused(f"offset is from 0 to {len(data)}")
        text, end = page_of(data, offset)
        rest = "That is the end." if end == len(data) else f"NOT THE END: {how} and offset {end}."
        tail = f"[bytes {offset} to {end} of {len(data)}. {rest}]"
        return [{"type": "text", "text": f"{head}\n{text}\n{tail}"}]

    def look(
        self, review: str, path: str, page: int = 1, crop: list[float] | None = None
    ) -> Content:
        """Return a picture of one page of a PDF, or of a picture file."""
        found = self._review(review)
        name, entry = self._entry(found, path)
        kind = PurePosixPath(name).suffix.lower()
        if kind != ".pdf" and kind not in PICTURES:
            raise Refused(f"{path} is not a PDF or a picture. Use `read`")
        left, top, right, bottom = crop or (0.0, 0.0, 1.0, 1.0)
        if not (0 <= left < right <= 1 and 0 <= top < bottom <= 1):
            raise Refused("crop is [left, top, right, bottom], each from 0 to 1")
        sizes = self._sizes(found, name, kind)
        if not 1 <= page <= len(sizes):
            raise Refused(f"{path} has pages 1 to {len(sizes)}")
        width, height = sizes[page - 1]
        box = (left * width, top * height, (right - left) * width, (bottom - top) * height)
        scale = LONG_SIDE / max(box[2:])
        if kind == ".pdf":
            scale = min(scale, MOST_DPI / 72)
            x, y, w, h = (max(round(v * scale), int(i > 1)) for i, v in enumerate(box))
            command = ["pdftoppm", "-png", "-r", f"{72 * scale:.4f}", "-f", str(page), "-l",
                       str(page), "-x", str(x), "-y", str(y), "-W", str(w), "-H", str(h),
                       f"/review/{name}"]  # fmt: skip
        else:
            command = ["python3", "-I", "-c", DRAW, f"/review/{name}",
                       *(f"{v:.3f}" for v in box), f"{min(scale, 4):.6f}"]  # fmt: skip
        status, data, err = in_the_box(found.folder, command, merge=False)
        if status or data[:8] != b"\x89PNG\r\n\x1a\n" or len(data) > KEPT_OUTPUT:
            raise Refused(f"no picture could be made: {err.decode('utf-8', 'replace')[:300]}")
        pixels = struct.unpack(">II", data[16:24])
        if max(pixels) > LONG_SIDE + 2:
            raise Refused("the picture came out too large")
        whole = (left, top, right, bottom) == (0, 0, 1, 1)
        if whole:
            found.seen.setdefault(name, set()).add(page)
        said = (
            f"[/review/{name}, sha256 {entry['sha256']}, page {page} of {len(sizes)}, "
            f"{'whole page' if whole else f'part {[left, top, right, bottom]}'}, "
            f"{pixels[0]} by {pixels[1]} pixels. For small print, ask for a smaller part]"
        )
        picture = {"type": "image", "data": base64.b64encode(data).decode(),
                   "mimeType": "image/png"}  # fmt: skip
        return [{"type": "text", "text": said}, picture]

    @staticmethod
    def _sizes(found: Review, name: str, kind: str) -> list[tuple[float, float]]:
        """Return each page's width and height as shown: points for a PDF, pixels otherwise."""
        if name not in found.pages:
            command = ["pdfinfo", "-f", "1", "-l", "99999", f"/review/{name}"]
            if kind != ".pdf":
                command = ["python3", "-I", "-c", SIZE, f"/review/{name}"]
            status, out, _ = in_the_box(found.folder, command, merge=False)
            text = out.decode("utf-8", "replace")
            sizes = re.findall(r"^Page +\d+ size: +([\d.]+) x ([\d.]+)", text, re.M)
            turns = re.findall(r"^Page +\d+ rot: +(\d+)", text, re.M) or ["0"] * len(sizes)
            if status or not sizes or len(sizes) != len(turns):
                raise Refused(f"/review/{name} could not be opened")
            found.pages[name] = [
                (float(h), float(w)) if int(turn) % 180 else (float(w), float(h))
                for (w, h), turn in zip(sizes, turns, strict=True)
            ]
        return found.pages[name]


#: Run inside the box, on picture files, so that no picture is ever decoded outside it.
SIZE = "import sys; from PIL import Image as I; i = I.open(sys.argv[1]); " \
       "print(f'Page 1 size: {i.width} x {i.height}')"
DRAW = """
import sys
from PIL import Image
x, y, w, h, scale = map(float, sys.argv[2:])
part = Image.open(sys.argv[1]).convert("RGB").crop((round(x), round(y), round(x + w), round(y + h)))
size = max(1, round(part.width * scale)), max(1, round(part.height * scale))
part.resize(size, Image.LANCZOS).save(sys.stdout.buffer, "PNG")
"""


def coverage(found: Review) -> dict[str, dict]:
    """Say of each file how much was given: whether every byte, and which pages were seen whole."""
    said = {}
    for name in sorted(found.given.keys() | found.seen.keys()):
        reached = 0
        for start, end in sorted(found.given.get(name, [])):
            if start > reached:
                break
            reached = max(reached, end)
        size, pages = found.files[name]["bytes"], found.pages.get(name)
        said[name] = {
            "sha256": found.files[name]["sha256"],
            "all_bytes": name in found.given and reached == size,
            "all_pages": bool(pages) and found.seen.get(name, set()) == {*range(1, len(pages) + 1)},
        }
    return said


# --- The protocol ----------------------------------------------------------------------------------


REVIEW = {"type": "string", "description": "The review's identity, from your instructions"}
PATH = {"type": "string", "description": "A listed file, such as /review/paper/vor.pdf"}
DESCRIBED: dict[str, tuple[str, dict, list[str]]] = {
    "run": (
        "Run one bash command on your files, which are under /review and read-only. There is no "
        "network, and nothing else of the computer is there. /tmp is empty and forgotten after "
        "each command. Python 3 with openpyxl, awk, pdftotext, and the usual tools are there. "
        "Output here does not count as having read a file: use `read` for that.",
        {"command": {"type": "string"}}, ["command"]),
    "more": (
        "Return a later part of a `run` command's long output.",
        {"call": {"type": "integer"}, "offset": {"type": "integer"}}, ["call", "offset"]),
    "read": (
        "Return a text file, exactly. If the answer says NOT THE END, call again with the offset "
        "it names. A file counts as read in full only when every part has been returned.",
        {"path": PATH, "offset": {"type": "integer"}}, ["path"]),
    "look": (
        "Return a picture of a page of a PDF, or of a picture file. A picture shows tables, "
        "figures, superscripts, and scanned pages as printed; pdftotext can lose or alter them. "
        "To enlarge small print, give `crop` as [left, top, right, bottom], each from 0 to 1.",
        {"path": PATH, "page": {"type": "integer"},
         "crop": {"type": "array", "items": {"type": "number"}, "minItems": 4, "maxItems": 4}},
        ["path"]),
}  # fmt: skip


def tool_list() -> list[dict]:
    """Return the tools as the protocol describes them."""
    return [
        {
            "name": name,
            "description": text,
            "inputSchema": {
                "type": "object",
                "properties": {"review": REVIEW, **properties},
                "required": ["review", *required],
                "additionalProperties": False,
            },
            "annotations": {"readOnlyHint": True, "openWorldHint": False},
            "_meta": {"anthropic/maxResultSizeChars": DECLARED, "anthropic/alwaysLoad": True},
        }
        for name, (text, properties, required) in DESCRIBED.items()
    ]


KINDS: dict[str, Callable[[Any], bool]] = {
    "string": lambda v: isinstance(v, str),
    "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
    "array": lambda v: isinstance(v, list) and len(v) == 4
    and all(isinstance(i, int | float) and not isinstance(i, bool) for i in v),
}


def call(tools: Tools, name: str, given: Any) -> dict:
    """Answer one call and log it. Every failure is an answer, never a crash."""
    started, content, failed = time.time(), [], False
    review = given.get("review") if isinstance(given, dict) else None
    try:
        if name not in DESCRIBED:
            raise Refused(f"there is no tool named {name}")
        _, properties, required = DESCRIBED[name]
        known = {"review": REVIEW, **properties}
        if not isinstance(given, dict) or set(given) - set(known):
            raise Refused(f"{name} takes {', '.join(known)}, and nothing else")
        for key in ("review", *required):
            if key not in given:
                raise Refused(f"{name} needs {key}")
        for key, value in given.items():
            if not KINDS[known[key]["type"]](value):
                raise Refused(f"{key} is not of the right kind")
        tools._review(review).calls += 1
        content = getattr(tools, name)(**given)
    except Refused as refusal:
        content, failed = [{"type": "text", "text": f"REFUSED: {refusal}"}], True
    except Exception as error:  # noqa: BLE001 - the reviewer must be told, and the log must show it.
        content, failed = [{"type": "text", "text": f"FAILED: {type(error).__name__}"}], True
    found = tools.open.get(review) if isinstance(review, str) else None
    if found:
        texts = [c["text"] for c in content if c["type"] == "text"]
        images = [digest(base64.b64decode(c["data"])) for c in content if c["type"] == "image"]
        row = {"call": found.calls, "tool": name, "given": given, "failed": failed,
               "text_sha256": [digest(t.encode()) for t in texts], "image_sha256": images,
               "at": round(started, 3), "seconds": round(time.time() - started, 3),
               "coverage": coverage(found)}  # fmt: skip
        with found.log.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(row) + "\n")
    return {"content": content, "isError": failed}


def answer(tools: Tools, message: dict) -> dict | None:
    """Return the reply to one message, or None if it wants none."""
    method, params = message.get("method"), message.get("params") or {}
    if "id" not in message:
        return None
    reply: dict[str, Any] = {"jsonrpc": "2.0", "id": message["id"]}
    if method == "initialize":
        wanted = params.get("protocolVersion")
        reply["result"] = {
            "protocolVersion": wanted if wanted in PROTOCOLS else PROTOCOLS[0],
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "review-box", "version": VERSION},
        }
    elif method == "ping":
        reply["result"] = {}
    elif method == "tools/list":
        reply["result"] = {"tools": tool_list()}
    elif method == "tools/call":
        reply["result"] = call(tools, params.get("name"), params.get("arguments") or {})
    else:
        reply["error"] = {"code": -32601, "message": "not known"}
    return reply


def serve(root: Path) -> None:
    """Answer messages, one a line, until standard input closes."""
    self_test()
    with tempfile.TemporaryDirectory(prefix="review-box-") as store:
        tools = Tools(root, Path(store))
        for line in sys.stdin:
            if not line.strip():
                continue
            try:
                reply = answer(tools, json.loads(line))
            except (ValueError, AttributeError):
                reply = {"jsonrpc": "2.0", "id": None,
                         "error": {"code": -32700, "message": "not understood"}}  # fmt: skip
            if reply is not None:
                sys.stdout.write(json.dumps(reply) + "\n")
                sys.stdout.flush()


def main() -> int:
    """Read the command line."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    sealing = commands.add_parser("seal")
    serving = commands.add_parser("serve")
    for each in (sealing, serving):
        each.add_argument("--root", type=Path, required=True)
    sealing.add_argument("--add", action="append", required=True, metavar="NAME=PATH")
    sealing.add_argument("--withheld", action="append", default=[], type=Path)
    given = parser.parse_args()
    os.umask(0o077)
    try:
        if given.command == "serve":
            serve(given.root)
        else:
            pairs = [item.partition("=") for item in given.add]
            print(seal(given.root, [(n, Path(p)) for n, _, p in pairs], given.withheld))
    except Refused as refusal:
        print(f"review-box: {refusal}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
