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

RECORD = "\x1e"  # start of a commit record
FIELD = "\x1f"  # between header fields
END_BODY = "\x1d"  # end of the body; numstat lines follow
LOG_FORMAT = f"{RECORD}%H{FIELD}%aN{FIELD}%aE{FIELD}%aI{FIELD}%cI{FIELD}%P{FIELD}%s{FIELD}%b{END_BODY}"
NUMSTAT_RE = re.compile(r"^(\d+|-)\t(\d+|-)\t(.+)$")
BRACE_RENAME_RE = re.compile(r"\{([^{}]*) => ([^{}]*)\}")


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

    @property
    def lines(self) -> int:
        return sum(f.added + f.removed for f in self.files)


def _env() -> dict[str, str]:
    """The environment for git subprocesses: never inherit a parent git process's repository.

    Git exports GIT_DIR, GIT_INDEX_FILE and GIT_WORK_TREE to hooks; left in place they would point every
    command at the hook's repository instead of the one being analysed."""
    skip = ("GIT_DIR", "GIT_INDEX_FILE", "GIT_WORK_TREE", "GIT_PREFIX")
    return {k: v for k, v in os.environ.items() if k not in skip}


def _git(repo: Path, *args: str) -> str:
    try:
        proc = subprocess.run(
            ["git", "-C", str(repo), *args], capture_output=True, text=True, errors="replace", check=False, env=_env()
        )
    except FileNotFoundError as e:  # git not installed
        raise NotARepo("git executable not found on PATH") from e
    if proc.returncode != 0:
        msg = proc.stderr.strip()
        if "not a git repository" in msg.lower() or "cannot change to" in msg.lower():
            raise NotARepo(msg)
        raise RuntimeError(f"git {' '.join(args[:2])} failed: {msg}")
    return proc.stdout


def ensure_repo(repo: Path) -> None:
    _git(repo, "rev-parse", "--git-dir")


def year_range(year: int) -> tuple[date, date]:
    return date(year, 1, 1), date(year, 12, 31)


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
    """git C-quotes paths with unusual characters: "caf\\303\\251.py"."""
    if len(path) >= 2 and path[0] == '"' and path[-1] == '"':
        try:
            inner = path[1:-1].encode("latin-1", "backslashreplace").decode("unicode_escape")
            return inner.encode("latin-1").decode("utf-8")
        except (UnicodeDecodeError, UnicodeEncodeError):
            return path[1:-1]
    return path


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


def read_commits(repo: Path, year: int, branch: str = "HEAD") -> list[Commit]:
    """All non-merge commits on ``branch`` authored (author-local time) in ``year``, newest first."""
    return read_commits_between(repo, *year_range(year), branch)


def read_commits_between(repo: Path, start: date, end: date, branch: str = "HEAD") -> list[Commit]:
    """Non-merge commits authored (author-local date) between ``start`` and ``end`` inclusive, newest first."""
    ensure_repo(repo)
    since, until = window(start, end)
    cmd = [
        "git", "-C", str(repo), "log", branch, "--no-merges", "--use-mailmap", "--numstat",
        f"--since={since}", f"--until={until}", f"--format={LOG_FORMAT}",
    ]
    proc = subprocess.Popen(
        cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, errors="replace", env=_env()
    )
    assert proc.stdout is not None
    commits: list[Commit] = []
    for raw in _iter_records(proc.stdout):
        c = _parse_record(raw)
        if c is not None and start <= c.authored.date() <= end:
            commits.append(c)
    proc.stdout.close()
    err = proc.stderr.read() if proc.stderr else ""
    rc = proc.wait()
    if rc != 0:
        if "not a git repository" in err.lower():
            raise NotARepo(err.strip())
        raise RuntimeError(f"git log failed: {err.strip()}")
    return commits


def first_seen(repo: Path, branch: str = "HEAD") -> dict[str, datetime]:
    """Earliest author date per lowercased email over all available history."""
    out = _git(repo, "log", branch, "--use-mailmap", f"--format=%aE{FIELD}%aI")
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


RELEASE_TAG_RE = r"^v?\d+(\.\d+)+"  # v1.2, 2.3.0rc1 — not viable/strict/…, ciflow/…, nightly


def tags_in_year(repo: Path, year: int, pattern: str = RELEASE_TAG_RE) -> list[tuple[str, datetime]]:
    """Tags created in ``year`` whose name matches ``pattern`` (release-looking by default)."""
    return tags_between(repo, *year_range(year), pattern)


def tags_between(repo: Path, start: date, end: date, pattern: str = RELEASE_TAG_RE) -> list[tuple[str, datetime]]:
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


def merge_count(repo: Path, year: int, branch: str = "HEAD") -> int:
    """Merge commits authored (author-local time) in ``year``."""
    return merge_count_between(repo, *year_range(year), branch)


def merge_count_between(repo: Path, start: date, end: date, branch: str = "HEAD") -> int:
    since, until = window(start, end)
    out = _git(repo, "log", branch, "--merges", f"--since={since}", f"--until={until}", "--format=%aI")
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


def all_time_commit_count(repo: Path, branch: str = "HEAD") -> int:
    return int(_git(repo, "rev-list", "--count", branch).strip() or 0)
