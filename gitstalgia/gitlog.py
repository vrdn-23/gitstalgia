"""Extract commit metadata from a local git repository.

One streamed ``git log --numstat`` pass per run. Only metadata is read:
hashes, author/committer identity and dates, parents, messages and the
per-file line counts. File contents are never touched.
"""
from __future__ import annotations

import os
import re
import subprocess
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path

from gitstalgia.textstats import extract_trailers

RECORD = "\x1e"  # start of a commit record
FIELD = "\x1f"  # between header fields
END_BODY = "\x1d"  # end of the body; numstat lines follow
LOG_FORMAT = f"{RECORD}%H{FIELD}%aN{FIELD}%aE{FIELD}%aI{FIELD}%cI{FIELD}%P{FIELD}%s{FIELD}%b{END_BODY}"
NUMSTAT_RE = re.compile(r"^(\d+|-)\t(\d+|-)\t(.+)$")
BRACE_RENAME_RE = re.compile(r"\{([^{}]*) => ([^{}]*)\}")
C_ESCAPE_RE = re.compile(rb"\\([0-7]{3}|.)")
C_ESCAPES = {b"a": b"\a", b"b": b"\b", b"t": b"\t", b"n": b"\n", b"v": b"\v", b"f": b"\f", b"r": b"\r",
             b'"': b'"', b"\\": b"\\"}


class NotARepo(Exception):
    """The path is not inside a git repository."""


@dataclass(slots=True)
class FileChange:
    added: int
    removed: int
    path: str
    binary: bool = False


@dataclass(slots=True)
class Commit:
    sha: str
    name: str
    email: str
    authored: datetime  # tz-aware, in the author's own UTC offset
    committed: datetime
    parents: list[str]
    subject: str
    body: str
    files: list[FileChange] = field(default_factory=list)
    _trailers: dict[str, list[str]] | None = field(default=None, init=False, repr=False, compare=False)

    @property
    def trailers(self) -> dict[str, list[str]]:
        """Parsed trailers (Co-authored-by, Reviewed-by, …), computed on first use."""
        if self._trailers is None:
            self._trailers = extract_trailers(self.body)
        return self._trailers

    @property
    def lines(self) -> int:
        return sum(f.added + f.removed for f in self.files)


def _env() -> dict[str, str]:
    """The environment for git subprocesses: never inherit a parent git process's repository.

    Git exports GIT_DIR, GIT_INDEX_FILE and GIT_WORK_TREE to hooks; left in place they would point every
    command at the hook's repository instead of the one being analysed."""
    skip = ("GIT_DIR", "GIT_INDEX_FILE", "GIT_WORK_TREE", "GIT_PREFIX")
    return {k: v for k, v in os.environ.items() if k not in skip}


def _spawn(repo: Path, args: tuple[str, ...]) -> subprocess.Popen[str]:
    """Start a git command. Callers put ``--end-of-options`` before any revision that comes from config,
    so a repo-local gitstalgia.toml cannot turn ``branch`` into a git option."""
    try:
        return subprocess.Popen(
            ["git", "-C", str(repo), *args],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, errors="replace", env=_env(),
        )
    except FileNotFoundError as e:  # git not installed
        raise RuntimeError("git executable not found on PATH") from e


def _raise_for(rc: int, stderr: str, what: str) -> None:
    if rc == 0:
        return
    msg = stderr.strip()
    low = msg.lower()
    if "not a git repository" in low or "cannot change to" in low:
        raise NotARepo(msg)
    raise RuntimeError(f"git {what} failed: {msg}")


def _git(repo: Path, *args: str) -> str:
    proc = _spawn(repo, args)
    out, err = proc.communicate()
    _raise_for(proc.returncode, err, " ".join(args[:2]))
    return out


def window(start: date, end: date) -> tuple[str, str]:
    """Committer-date window passed to git. Wider than the range: we filter
    precisely on the author's local date afterwards, and squash-merged work
    is often committed weeks after it was authored."""
    since = start - timedelta(days=1)
    until = end + timedelta(days=61)
    return f"{since.isoformat()} 00:00 +0000", f"{until.isoformat()} 00:00 +0000"


def resolve_rename(path: str) -> str:
    """Turn git's rename notation into the new path.

    ``src/{old => new}/x.py`` → ``src/new/x.py``; ``old.py => new.py`` → ``new.py``.
    """
    if "{" in path and "=>" in path:
        path = BRACE_RENAME_RE.sub(lambda m: m.group(2), path)
        path = path.replace("//", "/")
        return path
    if " => " in path:
        return path.split(" => ", 1)[1]
    return path


def _unquote(path: str) -> str:
    """git C-quotes paths with unusual characters: "caf\\303\\251.py" (octal UTF-8 bytes and \\t-style escapes)."""
    if not (len(path) >= 2 and path[0] == '"' and path[-1] == '"'):
        return path
    inner = path[1:-1]

    def one(m: re.Match[bytes]) -> bytes:
        esc = m.group(1)
        if len(esc) == 3:
            return bytes([int(esc, 8)])
        if esc in C_ESCAPES:
            return C_ESCAPES[esc]
        raise ValueError(esc)

    try:
        return C_ESCAPE_RE.sub(one, inner.encode("utf-8")).decode("utf-8")
    except (ValueError, UnicodeDecodeError):
        return inner


def _parse_record(raw: str) -> Commit | None:
    head, sep, tail = raw.partition(END_BODY)
    if not sep:
        return None
    parts = head.split(FIELD)
    if len(parts) != 8:
        return None
    sha, name, email, a_iso, c_iso, parents, subject, body = parts
    files: list[FileChange] = []
    for line in tail.splitlines():
        m = NUMSTAT_RE.match(line)
        if not m:
            continue
        a, r, p = m.groups()
        binary = a == "-"
        files.append(
            FileChange(
                added=0 if binary else int(a),
                removed=0 if binary else int(r),
                path=resolve_rename(_unquote(p)),
                binary=binary,
            )
        )
    return Commit(
        sha=sha,
        name=name.strip(),
        email=email.strip().lower(),
        authored=datetime.fromisoformat(a_iso),
        committed=datetime.fromisoformat(c_iso),
        parents=parents.split() if parents else [],
        subject=subject,
        body=body,
        files=files,
    )


def _iter_records(stream) -> Iterator[str]:
    buf = ""
    for chunk in iter(lambda: stream.read(1 << 16), ""):
        buf += chunk
        while True:
            start = buf.find(RECORD)
            if start < 0:
                buf = ""
                break
            nxt = buf.find(RECORD, start + 1)
            if nxt < 0:
                buf = buf[start:]
                break
            yield buf[start + 1 : nxt]
            buf = buf[nxt:]
    if buf.startswith(RECORD) and len(buf) > 1:
        yield buf[1:]


def read_commits_between(repo: Path, start: date, end: date, branch: str = "HEAD") -> list[Commit]:
    """Non-merge commits authored (author-local date) between ``start`` and ``end`` inclusive, newest first."""
    since, until = window(start, end)
    proc = _spawn(repo, (
        "log", "--no-merges", "--use-mailmap", "--numstat",
        f"--since={since}", f"--until={until}", f"--format={LOG_FORMAT}", "--end-of-options", branch,
    ))
    assert proc.stdout is not None and proc.stderr is not None
    commits: list[Commit] = []
    for raw in _iter_records(proc.stdout):
        c = _parse_record(raw)
        if c is not None and start <= c.authored.date() <= end:
            commits.append(c)
    proc.stdout.close()
    err = proc.stderr.read()
    _raise_for(proc.wait(), err, "log")
    return commits


def first_seen(repo: Path, branch: str = "HEAD") -> dict[str, datetime]:
    """Earliest author date per lowercased email over all available history."""
    out = _git(repo, "log", "--use-mailmap", f"--format=%aE{FIELD}%aI", "--end-of-options", branch)
    seen: dict[str, datetime] = {}
    for line in out.splitlines():
        if FIELD not in line:
            continue
        email, iso = line.split(FIELD, 1)
        email = email.strip().lower()
        try:
            dt = datetime.fromisoformat(iso.strip())
        except ValueError:
            continue
        if email not in seen or dt < seen[email]:
            seen[email] = dt
    return seen


def tags_between(repo: Path, start: date, end: date, pattern: str) -> list[tuple[str, datetime]]:
    """Tags created between ``start`` and ``end`` whose name matches ``pattern``, oldest first."""
    out = _git(repo, "for-each-ref", f"--format=%(refname:short){FIELD}%(creatordate:iso-strict)", "refs/tags")
    rx = re.compile(pattern)
    tags: list[tuple[str, datetime]] = []
    for line in out.splitlines():
        if FIELD not in line:
            continue
        name, iso = line.split(FIELD, 1)
        if not rx.search(name):
            continue
        try:
            dt = datetime.fromisoformat(iso.strip())
        except ValueError:
            continue
        if start <= dt.date() <= end:
            tags.append((name, dt))
    tags.sort(key=lambda t: t[1])
    return tags


def merge_count_between(repo: Path, start: date, end: date, branch: str = "HEAD") -> int:
    """Merge commits authored (author-local date) in the range."""
    since, until = window(start, end)
    out = _git(repo, "log", "--merges", f"--since={since}", f"--until={until}", "--format=%aI",
               "--end-of-options", branch)
    n = 0
    for line in out.split():
        try:
            if start <= datetime.fromisoformat(line).date() <= end:
                n += 1
        except ValueError:
            continue
    return n


def is_shallow(repo: Path) -> bool:
    return _git(repo, "rev-parse", "--is-shallow-repository").strip() == "true"
