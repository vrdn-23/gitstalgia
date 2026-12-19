"""Shared test helpers: build small real git repositories with fixed dates."""
from __future__ import annotations

import base64
import gzip
import json
import os
import re
import subprocess
from datetime import datetime
from pathlib import Path

import pytest

from gitstalgia.gitlog import Commit, FileChange


def git(repo: Path, *args: str, env: dict | None = None) -> str:
    """Run git in ``repo`` with a clean environment.

    GIT_* variables inherited from a parent git process (a pre-commit hook exports GIT_DIR and
    GIT_INDEX_FILE) are dropped so they cannot point a temporary repository at the real one, and the
    user's global config is ignored so commits need no identity beyond what ``env`` gives."""
    base = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    full_env = {**base, "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null"}
    if env:
        full_env.update(env)
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=True, capture_output=True, text=True, env=full_env
    ).stdout


def _identity(c: dict) -> dict[str, str]:
    return {
        "GIT_AUTHOR_NAME": c["name"],
        "GIT_AUTHOR_EMAIL": c["email"],
        "GIT_AUTHOR_DATE": c["date"],
        "GIT_COMMITTER_NAME": c.get("committer_name", c["name"]),
        "GIT_COMMITTER_EMAIL": c.get("committer_email", c["email"]),
        "GIT_COMMITTER_DATE": c.get("committer_date", c["date"]),
    }


def make_repo(path: Path, commits: list[dict]) -> Path:
    """Create a git repo at ``path`` with the given commits, in order.

    Each commit dict: name, email, date (ISO 8601 with offset), subject,
    files: {relative path: str | bytes}, optional body, optional tags (list[str]),
    optional renames: {old: new} applied with ``git mv`` before staging,
    optional branch (commit on that branch, created from the current one if new),
    optional merge_from (merge that branch with --no-ff instead of committing files).
    """
    path.mkdir(parents=True, exist_ok=True)
    git(path, "init", "-q", "-b", "main")
    branches, current = {"main"}, "main"
    for c in commits:
        env = _identity(c)
        branch = c.get("branch", "main")
        if branch != current:
            git(path, "checkout", "-q", *([] if branch in branches else ["-b"]), branch)
            branches.add(branch)
            current = branch
        if "merge_from" in c:
            git(path, "merge", "-q", "--no-ff", "--no-edit", c["merge_from"], env=env)
            continue
        for old, new in c.get("renames", {}).items():
            (path / new).parent.mkdir(parents=True, exist_ok=True)
            git(path, "mv", old, new)
        for rel, content in c.get("files", {}).items():
            target = path / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            if isinstance(content, bytes):
                target.write_bytes(content)
            else:
                target.write_text(content)
        git(path, "add", "-A")
        message = c["subject"] + ("\n\n" + c["body"] if c.get("body") else "")
        git(path, "commit", "-q", "--allow-empty", "--no-gpg-sign", "-m", message, env=env)
        for tag in c.get("tags", []):
            git(path, "tag", "-a", tag, "-m", tag, env=env)
    return path


def commit(name: str, email: str, date: str, subject: str, files: dict | None = None, **extra) -> dict:
    """Terse constructor for a commit spec."""
    return {"name": name, "email": email, "date": date, "subject": subject, "files": files or {}, **extra}


# ---- in-memory commits ------------------------------------------------------

def mk(name, email, when, subject="work", files=None, body="") -> Commit:
    """A Commit without a repository; the sha is derived from the arguments."""
    files = files or [FileChange(5, 2, "src/app.py")]
    return Commit(sha=f"{abs(hash((name, when, subject))):040x}"[:40], name=name, email=email,
                  authored=datetime.fromisoformat(when), committed=datetime.fromisoformat(when),
                  parents=["p"], subject=subject, body=body, files=files)


def sample_commits() -> list[Commit]:
    """Three humans, one bot, one AI co-author, a revert, a holiday and a New Year commit, all in 2026."""
    return [
        mk("Ana", "ana@x.com", "2026-01-05T09:00:00+01:00", "feat: start", [FileChange(100, 0, "src/app.py")]),
        mk("Ana", "ana@x.com", "2026-01-06T22:30:00+01:00", "fix: late night (#1)", [FileChange(3, 1, "src/app.py")]),
        mk("Ana", "ana@x.com", "2026-01-07T23:10:00+01:00", "fix: again (#2)", [FileChange(1, 0, "docs/README.md")]),
        mk("Bo", "bo@x.com", "2026-01-07T02:00:00-08:00", "[Perf] kernels", [FileChange(40, 10, "csrc/k.cu")],
           body="Co-authored-by: Ana <ana@x.com>\nReviewed-by: Cy <cy@x.com>"),
        mk("Bo", "bo@x.com", "2026-03-14T12:00:00-08:00", "Revert \"kernels\" (#3)", [FileChange(10, 40, "csrc/k.cu")],
           body="Co-authored-by: mergify[bot] <mergify@users.noreply.github.com>"),
        mk("Cy", "cy@x.com", "2026-06-20T15:00:00+09:00", "docs: guide", [FileChange(30, 0, "docs/guide.md")]),
        mk("Cy", "cy@x.com", "2026-06-21T15:00:00+09:00", "docs: more guide", [FileChange(12, 2, "docs/guide.md")]),
        mk("Cy", "cy@x.com", "2026-12-25T10:00:00+09:00", "chore: holiday bump", [FileChange(1, 1, "pyproject.toml")]),
        mk("dependabot[bot]", "dep@github.com", "2026-07-01T04:00:00+00:00", "chore(deps): bump x",
           [FileChange(2, 2, "requirements.txt")]),
        mk("Cy", "cy@x.com", "2026-01-01T00:30:00+09:00", "feat: new year 🎉", [FileChange(8, 0, "src/ny.py")],
           body="Co-authored-by: Claude Opus 5.5 <noreply@anthropic.com>"),
    ]


# ---- model helpers ----------------------------------------------------------

DATA_RE = re.compile(r'<script type="application/octet-stream" id="gitstalgia-data" data-encoding="gzip\+base64">([^<]*)</script>')


def embedded_model(html: str) -> dict:
    """The model a rendered page carries (compressed form)."""
    m = DATA_RE.search(html)
    assert m, "compressed data block missing"
    return json.loads(gzip.decompress(base64.b64decode(m.group(1))).decode("utf-8"))


def tiny_model(**over) -> dict:
    m = {"meta": {"name": "Demo", "year": 2026, "generated_at": "2026-12-18", "history_complete": True, "tool_version": "0.1.0"},
         "repo": {"commits": 1, "busiest_day": {"date": "2026-01-01", "commits": 1, "subject": "evil </script><!-- \u2028 x"}},
         "people": []}
    m.update(over)
    return m


SIX_COMMITS = [
    commit("Ana", "ana@x.com", "2026-01-05T09:00:00+01:00", "feat: start (#1)", {"src/app.py": "a\n"}),
    commit("Ana", "ana@x.com", "2026-02-06T22:30:00+01:00", "fix: late (#2)", {"src/app.py": "a\nb\n"}),
    commit("Bo", "bo@x.com", "2026-03-07T02:00:00-08:00", "[Perf] kernels", {"csrc/k.cu": "k\n"}),
    commit("Bo", "bo@x.com", "2026-04-08T12:00:00-08:00", "docs: guide", {"docs/g.md": "g\n"}),
    commit("Ana", "ana@x.com", "2026-05-09T15:00:00+01:00", "chore: tidy", {"src/app.py": "a\nb\nc\n"}),
    commit("dependabot[bot]", "49699333+dependabot[bot]@users.noreply.github.com", "2026-06-10T04:00:00+00:00",
           "chore(deps): bump", {"requirements.txt": "x==1\n"}),
]


@pytest.fixture(scope="session")
def six_commit_repo(tmp_path_factory) -> Path:
    """A small repository shared by the CLI tests; copy it before writing into it."""
    return make_repo(tmp_path_factory.mktemp("six") / "repo", SIX_COMMITS)
