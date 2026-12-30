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
  programs (all of ``/usr``, so installed packages can be seen), an empty ``/tmp``, no network, no
  home folder, and none of the server's own environment; and under a memory, process, time, and
  output limit. A filter closes the kernel's key store and other ways round those walls. If any part
  of that cannot be set up the call fails. There is no other way to run it.
- **Nothing in a command's output is ever used as a path.** Longer output is kept by the server,
  under the number of the call that made it, for that review alone.
- **Each call is logged** outside the box, before it is answered: the sha256 of each block that is
  returned, so that an audit can match the log to the transcript, and what the call gave, as plain
  facts, so that the audit need not read any text. A call that cannot be logged is refused.
  Only ``read`` and ``look`` count towards having read a file: a command's output never
  does. The server cannot tell two agents apart that use one identity, so an audit counts only the
  rows that match one agent's transcript.
- **A review is opened once.** After the server has stopped, or has refused a review, that identity
  is used up, and the files are sealed again for a new attempt.

Standard library only, so that nothing has to be installed for the server to start.
"""

from __future__ import annotations

import argparse
import base64
import functools
import hashlib
import json
import os
import platform
import pwd
import re
import secrets
import selectors
import shutil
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

VERSION = "0.6.0"
PROTOCOLS = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
#: Characters of text in one answer. Claude Code saves a longer result to a file unless the tool
#: declares more; the tools below declare ``DECLARED``.
PAGE, DECLARED = 40_000, 200_000
KEPT_OUTPUT = 4_000_000  # bytes of one command's output that can be paged through
ALL_KEPT = 64_000_000  # bytes of a review's outputs kept at once; the oldest go first
FILE_LIMIT = 64_000_000  # bytes that a command may write to any one file, its output included
SECONDS, MEMORY, TASKS = 60, "2G", 128
LONG_SIDE, MOST_DPI = 1_500, 600  # pixels on a picture's longer side; dots per inch at most
LEAST_DPI = 40  # a whole PDF page drawn smaller than this cannot be read, so it does not count
#: Bytes of a picture, at most. Claude Code sends a larger one on as a JPEG of its own making, so
#: that it can no longer be matched to what was given: in 75 real pictures none changed up to
#: 491,813 bytes, and all did from 531,242 (the rehearsal of 2026-12-29).
MOST_BYTES = 480_000
PICTURES = {".png", ".jpg", ".jpeg"}
#: Listed files under this name are also put where the box's own Python looks for added modules.
LIBRARY = "library"
PYTHON = "/usr/bin/python3"


class Refused(Exception):
    """A call that cannot be answered. The text goes to the reviewer."""


# --- The list of files ---------------------------------------------------------------------------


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

    def unreadable(error: OSError) -> None:
        """A folder that cannot be opened must not be passed over in silence."""
        raise Refused(f"{error.filename} cannot be opened")

    for folder, folders, files in os.walk(source, onerror=unreadable):
        folders.sort()
        if folder != str(source) and not folders and not files:
            raise Refused(f"{folder} is empty, and an empty folder cannot be listed")
        for path in (Path(folder) / entry for entry in sorted(folders + files)):
            if path.is_symlink():
                raise Refused(f"{path} is a link")
            if path.is_file():
                found.append((f"{name}/{path.relative_to(source).as_posix()}", path))
            elif not path.is_dir():
                raise Refused(f"{path} is neither a file nor a folder")
    return found


def kind_of(name: str, data: bytes) -> str:
    """Say how a file can be read: a PDF or a picture by its pages, text by its bytes, or not."""
    suffix = PurePosixPath(name).suffix.lower()
    if suffix == ".pdf" or suffix in PICTURES:
        return "pdf" if suffix == ".pdf" else "picture"
    try:
        return "other" if "\0" in data.decode("utf-8") else "text"
    except UnicodeDecodeError:
        return "other"


def seal(root: Path, added: list[tuple[str, Path]], withheld: list[Path],
         about: dict[str, str] | None = None) -> str:
    """Write one review's manifest and return its identity.

    ``about`` is kept in the manifest as it is, such as the versions of the library.

    A file is refused if it has the same content as a withheld one, unless both are empty. That
    also covers the withheld file itself, and a hard link to it.
    """
    barred = {digest(p.read_bytes()) for w in withheld for _, p in plain_files("withheld", w)}
    barred.discard(digest(b""))
    files: dict[str, dict] = {}
    for name, path in [item for n, p in added for item in plain_files(n, p)]:
        if not name.isprintable() or any(part in ("", ".", "..") for part in name.split("/")):
            raise Refused(f"{name!r} cannot be a name in the box")
        if name in files:
            raise Refused(f"{name} is listed twice")
        data = path.read_bytes()
        if digest(data) in barred:
            raise Refused(f"{name} is a withheld file, or a copy of one")
        files[name] = {"source": str(path), "bytes": len(data), "sha256": digest(data),
                       "kind": kind_of(name, data), "modified": int(path.stat().st_mtime)}
    if not files:
        raise Refused("the list is empty")
    for name in files:
        for parent in PurePosixPath(name).parents:
            if str(parent) in files:
                raise Refused(f"{parent} is listed as a file and as a folder")
    body = json.dumps(
        {"box": VERSION, "nonce": secrets.token_hex(16), "about": about or {}, "files": files},
        indent=1, sort_keys=True).encode()
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    review = digest(body)
    with (root / f"{review}.json").open("xb") as stream:
        stream.write(body)
    return review


# --- One review ----------------------------------------------------------------------------------


@dataclass
class Review:
    """One reviewer's frozen files, and the outputs that it can ask more of."""

    review: str
    files: dict[str, dict]
    folder: Path
    outputs: dict[int, bytes] = field(default_factory=dict)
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
                data = stream.read(entry["bytes"] + 1) if regular else None
        except OSError:
            data = None  # not b"", which is what an empty file should hold
        if data is None or len(data) != entry["bytes"] or digest(data) != entry["sha256"]:
            raise Refused(f"{name} is missing or has changed. Nothing can be read. Escalate")
        target = folder / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        os.utime(target, (entry["modified"], entry["modified"]))
    return Review(review, files, folder)


# --- The box -------------------------------------------------------------------------------------


#: For each kind of processor: its number in a filter, the numbers of the calls that are closed
#: (keys: add_key, request_key, keyctl), and the number of `socket`.
CALLS = {"x86_64": (0xC000003E, (248, 249, 250), 41), "aarch64": (0xC00000B7, (217, 218, 219), 198)}
IO_URING = (425, 426, 427)  # it could make sockets unseen by this filter
FAMILIES = (1, 2, 10)  # Unix, IPv4, and IPv6 sockets, which the box keeps to itself


def call_filter() -> bytes:
    """Return a seccomp filter that closes what ``bwrap`` leaves open.

    The kernel's key store is shared by every process of a session, so a key could carry something
    into the box, or from one review to the next. Some kinds of socket (vsock, for one) belong to
    no network namespace.
    """
    if platform.machine() not in CALLS:
        raise Refused(f"no filter is known for a {platform.machine()} processor")
    processor, keys, socket = CALLS[platform.machine()]
    load, equal, at_least, end = 0x20, 0x15, 0x35, 0x06
    allow, deny, kill = 0x7FFF0000, 0x00050001, 0x80000000
    steps = [(load, 0, 0, 4), (equal, 1, 0, processor), (end, 0, 0, kill)]
    steps += [(load, 0, 0, 0), (at_least, 0, 1, 0x40000000), (end, 0, 0, deny)]
    for number in (*keys, *IO_URING):
        steps += [(equal, 0, 1, number), (end, 0, 0, deny)]
    steps += [(equal, 0, 2 + 2 * len(FAMILIES), socket), (load, 0, 0, 16)]
    for family in FAMILIES:
        steps += [(equal, 0, 1, family), (end, 0, 0, allow)]
    steps += [(end, 0, 0, deny), (end, 0, 0, allow)]
    return b"".join(struct.pack("=HBBI", *step) for step in steps)


@functools.cache
def modules_folder() -> str:
    """Return where the box's own Python looks for added modules."""
    code = "import sys; print('%d.%d' % sys.version_info[:2])"
    done = subprocess.run([PYTHON, "-I", "-c", code], capture_output=True, text=True, check=True)
    return f"/usr/local/lib/python{done.stdout.strip()}/dist-packages"


def limited(command: list[str]) -> list[str]:
    """Return the command that runs ``command`` under the limits, with an empty environment.

    `env -i` matters: ``--clearenv`` clears only what ``bwrap`` starts. ``bwrap`` itself is process
    1 in the box, where /proc shows the environment that it was given.
    """
    return [
        "/usr/bin/systemd-run", "--user", "--scope", "--quiet", "--collect",
        "--expand-environment=no", "-p", f"MemoryMax={MEMORY}", "-p", "MemorySwapMax=0",
        "-p", f"TasksMax={TASKS}", "/usr/bin/env", "-i",
        "/usr/bin/prlimit", f"--fsize={FILE_LIMIT}", "--core=0", "--", *command,
    ]  # fmt: skip


def homes() -> list[str]:
    """Return the home folders that some services keep under /usr, keys included."""
    found = {entry.pw_dir for entry in pwd.getpwall()}
    return sorted(home for home in found if home.startswith(("/usr/share/", "/usr/lib/"))
                  and Path(home).is_dir())  # fmt: skip


def boxed(folder: Path, command: list[str], filter_at: int) -> list[str]:
    """Return the full command that runs ``command`` in the box."""
    walls = [
        "/usr/bin/bwrap", "--unshare-all", "--unshare-user", "--disable-userns",
        "--die-with-parent", "--new-session", "--cap-drop", "ALL", "--hostname", "box",
        "--clearenv",
        "--seccomp", str(filter_at),
        "--setenv", "PATH", "/usr/bin", "--setenv", "HOME", "/tmp",
        "--setenv", "LANG", "C.UTF-8", "--setenv", "PYTHONDONTWRITEBYTECODE", "1",
        "--ro-bind", "/usr", "/usr", "--tmpfs", "/usr/local", "--tmpfs", "/usr/src",
        "--symlink", "usr/bin", "/bin", "--symlink", "usr/lib", "/lib",
        "--symlink", "usr/lib64", "/lib64",
        "--ro-bind", "/etc/alternatives", "/etc/alternatives",
        "--ro-bind", "/etc/ld.so.cache", "/etc/ld.so.cache",
        "--ro-bind", "/etc/fonts", "/etc/fonts",
        "--proc", "/proc", "--ro-bind", "/dev/null", "/proc/keys",
        "--ro-bind", "/dev/null", "/proc/key-users", "--dev", "/dev",
        "--size", "268435456", "--tmpfs", "/tmp",
        "--ro-bind", str(folder), "/review",
    ]  # fmt: skip
    for home in homes():
        walls += ["--tmpfs", home]
    if (folder / LIBRARY).is_dir():
        walls += ["--ro-bind", str(folder / LIBRARY), modules_folder()]
    return limited([*walls, "--remount-ro", "/", "--chdir", "/review", "--", *command])


def collect(process: subprocess.Popen, most: int, until: float) -> tuple[bytes, bytes, bool]:
    """Read a command's output and errors until both end, or ``most`` bytes, or the time is up.

    Pipes, and not files: a command that opens /dev/stdout again would empty a file, or write over
    what is already there. Returns the output, the first errors, and whether the output was cut.
    """
    out, err = bytearray(), bytearray()
    with selectors.DefaultSelector() as waiting:
        waiting.register(process.stdout, selectors.EVENT_READ, out)
        if process.stderr is not None:
            waiting.register(process.stderr, selectors.EVENT_READ, err)
        while waiting.get_map():
            left = until - time.monotonic()  # looked at even when there is always more to read
            ready = waiting.select(left) if left > 0 else []
            if not ready:
                raise Refused(f"stopped after {SECONDS} seconds")
            for key, _ in ready:
                piece = os.read(key.fd, 65_536)
                if not piece:
                    waiting.unregister(key.fileobj)
                elif key.data is out:
                    out += piece
                    if len(out) > most:
                        return bytes(out[:most]), bytes(err), True
                elif len(err) < 2_000:
                    err += piece
    return bytes(out), bytes(err[:2_000]), False


def in_the_box(
    folder: Path, command: list[str], merge: bool
) -> tuple[int | None, bytes, bytes]:
    """Run one command in the box and return its status, output, and errors.

    The command is started by a shell in the box, which first writes a word that only this call
    knows. Without that word the box never started, and what came out is not the command's. The
    status is None for a command that was stopped because it wrote more than is kept.
    """
    word = secrets.token_hex(16).encode()
    started = ["/usr/bin/bash", "-c", 'printf %s "$0"; exec "$@"', word.decode(), *command]
    needed = ("XDG_RUNTIME_DIR", "DBUS_SESSION_BUS_ADDRESS")  # for systemd-run, and no further
    with tempfile.TemporaryFile() as closed:
        closed.write(call_filter())
        closed.seek(0)
        try:
            process = subprocess.Popen(
                boxed(folder, started, closed.fileno()),
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT if merge else subprocess.PIPE,
                start_new_session=True,
                pass_fds=(closed.fileno(),),
                env={key: os.environ[key] for key in needed if key in os.environ},
            )
        except OSError as error:
            raise Refused(f"the box could not be started ({error.strerror})") from None
        with process:
            try:
                until = time.monotonic() + SECONDS  # one deadline, for the output and the end
                out, wrong, cut = collect(process, KEPT_OUTPUT + len(word), until)
                status = None if cut else process.wait(max(until - time.monotonic(), 0))
            except subprocess.TimeoutExpired:
                raise Refused(f"stopped after {SECONDS} seconds") from None
            finally:
                if process.poll() is None:
                    os.killpg(process.pid, signal.SIGKILL)
    if not out.startswith(word):
        said = (out[:300] + wrong[:300]).decode("utf-8", "replace")
        raise Refused(f"the box did not start, so nothing was run: {said}")
    return status, out[len(word):], wrong


#: Each line is a wall, and what is printed when it is down. Run in the box by the self-test.
WALLS = """
inside() { find "$@" -mindepth 1 2>/dev/null | head -1; }
[ "$(ls -A / | tr '\\n' ' ')" = "bin dev etc lib lib64 proc review tmp usr " ] || echo /
[ -z "$(inside /tmp)" ] || echo folders
key=$1; shift; [ -z "$(inside "$@")" ] || echo "a service's home"
usual='core|console|fd|full|null|ptmx|pts|random|shm|stderr|stdin|stdout|tty|urandom|zero'
[ -z "$(ls -A /dev | grep -vxE "$usual")" ] || echo /dev
[ "$(ulimit -f)" = 62500 ] || echo "no limit on a file's size"
[ -z "$(cat /proc/keys /proc/key-users 2>/dev/null)" ] || echo "the names of keys"
[ "$(ls /etc | sort | tr '\\n' ' ')" = "alternatives fonts ld.so.cache " ] || echo /etc
[ -z "$(inside /usr/local /usr/src)" ] || echo /usr/local
[ "$(ls /proc | grep -c '^[0-9]')" -lt 8 ] || echo processes
[ "$(tr -d '\\0' < /proc/1/environ | wc -c)" = 0 ] || echo "the server's environment"
names="HOME LANG PATH PWD PYTHONDONTWRITEBYTECODE SHLVL _ "
[ "$(env | cut -d= -f1 | sort | tr '\\n' ' ')" = "$names" ] || echo environment
[ "$(tail -n +3 /proc/net/dev | cut -d: -f1 | tr -d ' ')" = lo ] || echo network
if touch /review/x 2>/dev/null; then echo "/review is writable"; fi
if touch /x 2>/dev/null; then echo "/ is writable"; fi
if unshare --user true 2>/dev/null; then echo namespaces; fi
[ "$(cat /review/probe)" = here ] || echo /review
python3 -I -c "
import ctypes, socket, sys
libc = ctypes.CDLL(None, use_errno=True)
if libc.syscall(int(sys.argv[1]), 0, -3, 0) != -1 or ctypes.get_errno() != 1: print('keys')
try: socket.socket(40, socket.SOCK_STREAM); print('sockets')
except PermissionError: pass
except OSError: print('sockets')
" "$key"
echo done
"""
SAMPLE = (b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj 2 0 obj<</Type/Pages/Kids[3 0 R]"
          b"/Count 1>>endobj 3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 90 60]>>endobj\n"
          b"trailer<</Root 1 0 R>>\n")  # fmt: skip


def self_test() -> None:
    """Refuse to serve unless every wall and limit is up, and pages can be drawn."""
    script = ('cat "/sys/fs/cgroup$(cut -d: -f3 /proc/self/cgroup)"/'
              '{memory.max,pids.max,memory.swap.max}')  # fmt: skip
    done = subprocess.run(limited(["/usr/bin/bash", "-c", script]), capture_output=True, text=True,
                          timeout=SECONDS, check=False)  # fmt: skip
    agreed = [str(int(MEMORY[:-1]) * 2**30), str(TASKS), "0"]
    if done.returncode or done.stdout.split() != agreed:
        raise Refused(f"the box is not sound: limits ({(done.stdout + done.stderr)[:200]})")
    with tempfile.TemporaryDirectory() as place:
        folder = Path(place)
        (folder / "probe").write_text("here")
        (folder / "page.pdf").write_bytes(SAMPLE)
        keyctl = str(CALLS[platform.machine()][1][2]) if platform.machine() in CALLS else "0"
        command = ["/usr/bin/bash", "-c", WALLS, "walls", keyctl, *homes(), "/usr/src"]
        _, out, _ = in_the_box(folder, command, merge=True)
        if out != b"done\n":
            raise Refused(f"the box is not sound: {out[:300].decode('utf-8', 'replace')}")
        review = Review("", {"page.pdf": {"sha256": ""}}, folder)
        if Tools.sizes(review, "page.pdf", ".pdf") != [(90.0, 60.0)]:
            raise Refused("the box is not sound: pages cannot be measured")
        Tools.draw(review, "page.pdf", ".pdf", 1, (0.0, 0.0, 1.0, 1.0))
        command = [PYTHON, "-I", "-c", "import PIL.Image, PIL.ImageOps"]
        status, out, _ = in_the_box(folder, command, merge=True)
        if status != 0:
            raise Refused(f"the box is not sound: no pictures ({out[-200:].decode()})")


# --- What a reviewer can ask for -----------------------------------------------------------------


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
        self.root, self.store, self.server = root, store, secrets.token_hex(8)
        self.calls = 0
        self.gave: dict[str, Any] = {}  # what the call being answered gives, as plain facts
        self.open: dict[str, Review] = {}
        self.refused: dict[str, str] = {}

    def record_of(self, review: Any) -> Path:
        """Return the log for a review's calls, or the server's own for any other call.

        A review has a log once it has been opened, or refused. So a first call that is wrongly
        made does not use the review up.
        """
        if isinstance(review, str) and (review in self.open or review in self.refused):
            return self.root / f"{review}.log.jsonl"
        return self.root / f"server-{self.server}.log.jsonl"

    def _open(self, review: str, folder: Path) -> None:
        """Freeze a review's files, and write that it was done as the first row of its log.

        The log is made first, and only once, so that no second server can open the review.
        """
        with (self.root / f"{review}.log.jsonl").open("x", encoding="utf-8") as log:
            found = freeze(self.root, review, folder)
            log.write(json.dumps({"server": self.server, "opened": review,
                                  "files": len(found.files), "at": round(time.time(), 3)}) + "\n")
        self.open[review] = found

    def _review(self, review: str) -> Review:
        """Return an open review. The first call opens it: once only, whatever comes of it."""
        if review in self.refused:
            raise Refused(self.refused[review])
        if review not in self.open:
            known = re.fullmatch(r"[0-9a-f]{64}", review)
            if not known or not (self.root / f"{review}.json").is_file():
                raise Refused("there is no such review")
            folder = Path(tempfile.mkdtemp(dir=self.store))
            try:
                self._open(review, folder)
            except FileExistsError:
                self.refused[review] = "this review has been opened before. Escalate"
            except Refused as refusal:
                self.refused[review] = str(refusal)
            except OSError as error:
                self.refused[review] = f"the files could not be copied ({error.strerror}). Escalate"
            if review in self.refused:
                shutil.rmtree(folder)
                raise Refused(self.refused[review])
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
        number = self.calls
        found.outputs[number] = out
        while sum(map(len, found.outputs.values())) > ALL_KEPT:
            del found.outputs[min(found.outputs)]
        head = f"[call {number}: exit status {status}; {len(out)} bytes]"
        if status is None:
            head = f"[call {number}: STOPPED after {len(out)} bytes, the most that is kept]"
        return self._part(head, out, 0, f"`more` with call {number}")

    def more(self, review: str, call: int, offset: int) -> Content:
        """Return a later part of an earlier command's output."""
        found = self._review(review)
        if call not in found.outputs:
            raise Refused(f"call {call} is not a command of yours, or is no longer kept")
        out = found.outputs[call]
        return self._part(f"[call {call}, continued]", out, offset, f"`more` with call {call}")

    def read(self, review: str, path: str, offset: int = 0) -> Content:
        """Return a listed file's text from ``offset`` on."""
        found = self._review(review)
        name, entry = self._entry(found, path)
        data = (found.folder / name).read_bytes()
        text = entry["kind"] == "text"
        if text and 0 < offset < len(data) and data[offset] & 0xC0 == 0x80:
            raise Refused(f"offset {offset} is inside a character. Use the offset that the last "
                          f"answer named")
        head = f"[/review/{name}: {len(data)} bytes, sha256 {digest(data)}]"
        if not text:
            head = head[:-1] + ". NOT A TEXT FILE, so this does not count as having read it]"
        part = self._part(head, data, offset, f"`read` /review/{name}")
        self.gave = {"file": name, "sha256": digest(data), "from": offset,
                     "to": page_of(data, offset)[1]}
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
        name, _ = self._entry(found, path)
        kind = PurePosixPath(name).suffix.lower()
        if kind != ".pdf" and kind not in PICTURES:
            raise Refused(f"{path} is not a PDF or a picture. Use `read`")
        left, top, right, bottom = crop or (0.0, 0.0, 1.0, 1.0)
        if not (0 <= left < right <= 1 and 0 <= top < bottom <= 1):
            raise Refused("crop is [left, top, right, bottom], each from 0 to 1")
        sizes = self.sizes(found, name, kind)
        if not 1 <= page <= len(sizes):
            raise Refused(f"{path} has pages 1 to {len(sizes)}")
        data, pixels, wrong = self.draw(found, name, kind, page, (left, top, right, bottom))
        whole = (left, top, right, bottom) == (0, 0, 1, 1)
        size = max(sizes[page - 1])
        small = kind == ".pdf" and (max(pixels) / size * 72 < LEAST_DPI or min(pixels) < 50)
        seen = digest((found.folder / name).read_bytes())
        self.gave = {"file": name, "sha256": seen, "page": page, "pages": len(sizes),
                     "whole": whole, "large_enough": not small, "complaint": wrong}
        shown = "whole page" if whole else f"part {[left, top, right, bottom]}"
        if whole and small:
            shown = "the page, TOO SMALL TO READ, so it does not count as seen"
        said = (
            f"[/review/{name}, sha256 {seen}, page {page} of {len(sizes)}, "
            f"{shown}, "
            f"{pixels[0]} by {pixels[1]} pixels. For small print, ask for a smaller part]"
        )
        if data[25] == 3:  # a palette, which only FIT makes
            said += ("\n[Shown in 256 colours, to keep it small, so a shade may be a little off. "
                     "To judge a colour, ask for a smaller part]")
        if wrong:
            said += f"\n[DRAWN WITH ERRORS, so something on the page may be missing: {wrong}]"
        picture = {"type": "image", "data": base64.b64encode(data).decode(),
                   "mimeType": "image/png"}  # fmt: skip
        return [{"type": "text", "text": said}, picture]

    @staticmethod
    def draw(
        found: Review, name: str, kind: str, page: int, crop: tuple[float, float, float, float]
    ) -> tuple[bytes, tuple[int, int], str]:
        """Draw part of a page in the box: the picture, its size in pixels, and any complaint."""
        width, height = Tools.sizes(found, name, kind)[page - 1]
        left, top, right, bottom = crop
        box = (left * width, top * height, (right - left) * width, (bottom - top) * height)
        scale = LONG_SIDE / max(box[2:])
        if kind == ".pdf":
            scale = min(scale, MOST_DPI / 72)
            x, y, w, h = (max(round(v * scale), int(i > 1)) for i, v in enumerate(box))
            command = ["pdftoppm", "-png", "-cropbox", "-r", f"{72 * scale:.4f}", "-f", str(page),
                       "-l", str(page), "-x", str(x), "-y", str(y), "-W", str(w), "-H", str(h),
                       f"/review/{name}"]  # fmt: skip
        else:
            command = [PYTHON, "-I", "-c", OPEN + DRAW, f"/review/{name}",
                       *(f"{v:.3f}" for v in box), f"{min(scale, 4):.6f}"]  # fmt: skip
        pipe = f'set -o pipefail; fit=$1 most=$2; shift 2; "$@" | {PYTHON} -I -c "$fit" "$most"'
        command = ["/usr/bin/bash", "-c", pipe, "fit", FIT, str(MOST_BYTES), *command]
        status, data, err = in_the_box(found.folder, command, merge=False)
        wrong = err.decode("utf-8", "replace").strip()[:300]
        if status != 0 or data[:8] != b"\x89PNG\r\n\x1a\n":  # None: it was cut off
            raise Refused(f"no picture could be made: {wrong or 'it came out too large'}")
        pixels = struct.unpack(">II", data[16:24])
        if max(pixels) > LONG_SIDE + 2:
            raise Refused("the picture came out too large")
        return data, pixels, wrong

    @staticmethod
    def sizes(found: Review, name: str, kind: str) -> list[tuple[float, float]]:
        """Return each page's width and height as shown: points for a PDF, pixels otherwise.

        `pdfinfo` prints the title and other text from the file among its own lines, and such text
        can hold anything. So the whole output must have exactly one count of the pages, and exactly
        one size and one rotation for each page, in order. A file that adds one is refused.
        """
        if name not in found.pages:
            command = ["pdfinfo", "-f", "1", "-l", "99999", f"/review/{name}"]
            if kind != ".pdf":
                command = [PYTHON, "-I", "-c", OPEN + SIZE, f"/review/{name}"]
            status, out, err = in_the_box(found.folder, command, merge=False)
            text, number = out.decode("utf-8", "replace"), r"([\d.]+(?:e[+-]?\d+)?)"
            counts = re.findall(r"^Pages:(.*)$", text, re.M)
            sizes = re.findall(rf"^Page +(\d+) size: +{number} x {number}", text, re.M)
            turns = re.findall(r"^Page +(\d+) rot: +(\d+)", text, re.M)
            if status != 0 or len(counts) != 1 or not re.fullmatch(r" +[1-9]\d{0,4}", counts[0]):
                why = err.decode("utf-8", "replace").strip()[-200:]
                raise Refused(f"/review/{name} could not be opened. {why}")
            order = [str(n) for n in range(1, int(counts[0]) + 1)]
            lines = len(re.findall(r"^Page +\d+ size:", text, re.M))
            if [s[0] for s in sizes] != order or [t[0] for t in turns] != order or (
                lines != len(order)
            ):
                raise Refused(f"/review/{name} does not give one size for each of its pages")
            found.pages[name] = [
                (float(h), float(w)) if int(turn) % 180 else (float(w), float(h))
                for (_, w, h), (_, turn) in zip(sizes, turns, strict=True)
            ]
            if any(not 0 < side < 1e7 for size in found.pages[name] for side in size):
                raise Refused(f"/review/{name} has a page of no usable size")
        return found.pages[name]


#: Run inside the box, on picture files, so that no picture is ever decoded outside it. A picture
#: is shown as a viewer would show it: turned as it asks to be, and on white where it is clear.
OPEN = """
import sys
from PIL import Image, ImageOps
i = Image.open(sys.argv[1])
if getattr(i, "n_frames", 1) != 1: sys.exit("it holds several pictures, not one")
i = ImageOps.exif_transpose(i)
if i.mode == "F": sys.exit("its values are not colours")
if i.mode.startswith("I"): i = i.convert("I").point(lambda v: v * (1 / 257)).convert("L")
i = i.convert("RGBA")
i = Image.alpha_composite(Image.new("RGBA", i.size, "white"), i).convert("RGB")
"""
SIZE = "print(f'Pages: 1\\nPage 1 size: {i.width} x {i.height}\\nPage 1 rot: 0')"
DRAW = """
x, y, w, h, scale = map(float, sys.argv[2:])
part = i.crop((round(x), round(y), round(x + w), round(y + h)))
size = max(1, round(part.width * scale)), max(1, round(part.height * scale))
part.resize(size, Image.LANCZOS).save(sys.stdout.buffer, "PNG")
"""
#: Keeps a drawn picture under a number of bytes: by 256 colours, and only then by drawing it
#: smaller. Half of the 256 go first to the picture's own solid colours, the commonest first, and
#: the rest to everything else. Left to itself, Pillow shares them out by how many pixels each
#: covers, and small symbols on a busy page take another symbol's colour: brown came out maroon,
#: and green black, on a map of the corpus (the audit of 2026-12-29). Its ``kmeans`` mends that
#: too, but has no limit on its time.
FIT = """
import io, sys
from PIL import Image
NONE = Image.Dither.NONE
def few(i):
    own, every = [], i.getcolors(2 ** 20) or []  # none to keep, if nearly every pixel is its own
    for _, c in sorted((x for x in every if x[0] >= 60), reverse=True):
        if len(own) < 128 and all(max(abs(a - b) for a, b in zip(c, o)) > 12 for o in own):
            own.append(c)
    left = 256 - len(own)
    rest = i.quantize(left, dither=NONE).getpalette()[:3 * left]
    table = Image.new("P", (1, 1))
    table.putpalette([v for c in own for v in c] + rest)
    return i.quantize(palette=table, dither=NONE)
data, most = sys.stdin.buffer.read(), int(sys.argv[1])
if not data: sys.exit(1)
if len(data) > most:
    whole = Image.open(io.BytesIO(data)).convert("RGB")
    size = whole.size
    while len(data) > most:
        out = io.BytesIO()
        part = whole if size == whole.size else whole.resize(size, Image.LANCZOS)
        few(part).save(out, "PNG", optimize=True)
        data, size = out.getvalue(), tuple(max(1, round(side * 0.85)) for side in size)
sys.stdout.buffer.write(data)
"""


# --- The protocol --------------------------------------------------------------------------------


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


def call(tools: Tools, name: Any, given: Any, meta: Any = None) -> dict:
    """Log and answer one call. Every failure is an answer, never a crash.

    ``meta`` is what came with the request. Claude Code may name the call and the agent in it. That
    is not documented, so it is kept to explain a difference, and nothing rests on it.
    """
    started, content, failed = time.time(), [], False
    tools.calls += 1
    tools.gave = {}
    review = given.get("review") if isinstance(given, dict) else None
    try:
        if not isinstance(name, str) or name not in DESCRIBED:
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
        content = getattr(tools, name)(**given)
    except Refused as refusal:
        content, failed = [{"type": "text", "text": f"REFUSED: {refusal}".strip()}], True
    except Exception as error:  # noqa: BLE001 - tell the reviewer, and show it in the log
        content, failed = [{"type": "text", "text": f"FAILED: {type(error).__name__}"}], True
    for part in content:
        if part["type"] == "text":  # half of a character pair cannot be sent, or fingerprinted
            part["text"] = part["text"].encode("utf-8", "backslashreplace").decode()
    found = tools.open.get(review) if isinstance(review, str) else None
    row = {"server": tools.server, "call": tools.calls, "tool": name, "given": given,
           "failed": failed,
           "blocks": [[c["type"], digest(c["text"].encode() if c["type"] == "text"
                                         else base64.b64decode(c["data"]))] for c in content],
           "gave": {} if failed else tools.gave,
           "at": round(started, 3), "seconds": round(time.time() - started, 3),
           "sent_with": {k: v for k, v in meta.items() if k.startswith("claudecode/")
                         and isinstance(v, str)} if isinstance(meta, dict) else {}}  # fmt: skip
    try:
        with tools.record_of(review).open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(row) + "\n")
    except OSError:
        text = "REFUSED: the record of this call could not be written. Escalate"
        if found:  # what was just given is on no record, so nothing more can rest on it
            tools.refused[found.review] = text.removeprefix("REFUSED: ")
            shutil.rmtree(tools.open.pop(found.review).folder)
        return {"content": [{"type": "text", "text": text}], "isError": True}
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
        reply["result"] = call(tools, params.get("name"), params.get("arguments") or {},
                               params.get("_meta"))
    else:
        reply["error"] = {"code": -32601, "message": "not known"}
    return reply


def serve(root: Path) -> None:
    """Answer messages, one a line, until standard input closes."""
    # So that the frozen copies are cleared away when the server is told to stop.
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    self_test()
    with tempfile.TemporaryDirectory(prefix="review-box-") as store:
        tools = Tools(root, Path(store))
        for line in sys.stdin:
            if not line.strip():
                continue
            message = None
            try:
                message = json.loads(line)
                reply = answer(tools, message)
            except (ValueError, AttributeError, TypeError, RecursionError):
                known = message.get("id") if isinstance(message, dict) else None
                reply = {"jsonrpc": "2.0", "id": known,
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
