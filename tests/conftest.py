"""Shared test helpers: build small real git repositories with fixed dates."""
from __future__ import annotations

import os
import subprocess
from pathlib import Path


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
