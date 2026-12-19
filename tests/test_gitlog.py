from datetime import UTC, date, datetime

import pytest
from conftest import commit, make_repo

from gitstalgia.gitlog import (
    NotARepo,
    first_seen,
    is_shallow,
    merge_count,
    read_commits,
    read_commits_between,
    resolve_rename,
    tags_between,
    tags_in_year,
)


def test_read_commits_filters_to_year(tmp_path):
    repo = make_repo(
        tmp_path / "r",
        [
            commit("Ana", "ana@x.com", "2025-12-31T23:30:00+09:00", "old year", {"a.py": "1\n"}),
            commit("Ana", "ana@x.com", "2026-01-01T00:10:00-08:00", "new year", {"a.py": "1\n2\n"}),
            commit("Bo", "bo@x.com", "2026-06-01T12:00:00+00:00", "summer", {"b.py": "x\n"}),
            commit("Bo", "bo@x.com", "2027-01-01T00:00:01+00:00", "next year", {"b.py": "y\n"}),
        ],
    )
    commits = read_commits(repo, 2026)
    assert [c.subject for c in commits] == ["summer", "new year"]  # newest first, as git log


def test_author_local_hour_uses_offset(tmp_path):
    repo = make_repo(
        tmp_path / "r",
        [commit("Ana", "ana@x.com", "2026-03-01T23:00:00+05:30", "late", {"a.py": "1\n"})],
    )
    (c,) = read_commits(repo, 2026)
    assert c.authored.hour == 23
    assert c.authored.utcoffset().total_seconds() == 5.5 * 3600
    assert c.authored.astimezone(UTC).hour == 17


def test_numstat_rename_and_binary(tmp_path):
    repo = make_repo(
        tmp_path / "r",
        [
            commit("Ana", "ana@x.com", "2026-01-05T10:00:00+00:00", "add", {"src/old/x.py": "a\nb\nc\n"}),
            commit(
                "Ana", "ana@x.com", "2026-01-06T10:00:00+00:00", "rename and binary",
                {"img.png": b"\x89PNG\r\n\x1a\n\x00\x01\x02"}, renames={"src/old/x.py": "src/new/x.py"},
            ),
        ],
    )
    newest = read_commits(repo, 2026)[0]
    by_path = {f.path: f for f in newest.files}
    assert set(by_path) == {"src/new/x.py", "img.png"}
    assert by_path["img.png"].binary is True
    assert by_path["img.png"].added == 0 and by_path["img.png"].removed == 0
    assert by_path["src/new/x.py"].added == 0 and by_path["src/new/x.py"].removed == 0
    assert newest.lines == 0


def test_resolve_rename_forms():
    assert resolve_rename("src/{old => new}/x.py") == "src/new/x.py"
    assert resolve_rename("old.py => new.py") == "new.py"
    assert resolve_rename("a/{ => sub}/x.py") == "a/sub/x.py"
    assert resolve_rename("a/{sub => }/x.py") == "a/x.py"
    assert resolve_rename("plain/path.py") == "plain/path.py"


def test_body_and_subject_with_separators(tmp_path):
    body = "First paragraph | with pipe\n\nSigned-off-by: Ana <ana@x.com>\nCo-authored-by: Bo <bo@x.com>"
    repo = make_repo(
        tmp_path / "r",
        [commit("Ana", "ana@x.com", "2026-02-01T10:00:00+00:00", "fix: thing | other (#12)", {"a.py": "1\n"}, body=body)],
    )
    (c,) = read_commits(repo, 2026)
    assert c.subject == "fix: thing | other (#12)"
    assert c.body.strip() == body
    assert c.files[0].added == 1
    assert c.parents == []


def test_first_seen_earliest(tmp_path):
    repo = make_repo(
        tmp_path / "r",
        [
            commit("Ana", "ana@x.com", "2024-05-01T10:00:00+00:00", "a", {"a.py": "1\n"}),
            commit("Ana", "ANA@x.com", "2026-01-01T10:00:00+00:00", "b", {"a.py": "2\n"}),
            commit("Bo", "bo@x.com", "2026-03-01T10:00:00+00:00", "c", {"b.py": "1\n"}),
        ],
    )
    seen = first_seen(repo)
    assert seen["ana@x.com"] == datetime.fromisoformat("2024-05-01T10:00:00+00:00")
    assert seen["bo@x.com"].year == 2026


def test_tags_in_year(tmp_path):
    repo = make_repo(
        tmp_path / "r",
        [
            commit("Ana", "ana@x.com", "2025-11-01T10:00:00+00:00", "a", {"a.py": "1\n"}, tags=["v0.9"]),
            commit("Ana", "ana@x.com", "2026-02-01T10:00:00+00:00", "b", {"a.py": "2\n"},
                   tags=["v1.0", "v1.0.1", "viable/strict/1767306334", "ciflow/trunk/123", "2.3.0rc1", "nightly"]),
        ],
    )
    tags = tags_in_year(repo, 2026)
    assert sorted(t for t, _ in tags) == ["2.3.0rc1", "v1.0", "v1.0.1"]
    assert len(tags_in_year(repo, 2026, pattern=".*")) == 6
    assert all(d.year == 2026 for _, d in tags)


def test_merge_count(tmp_path):
    repo = make_repo(
        tmp_path / "r",
        [commit("Ana", "ana@x.com", "2026-01-01T10:00:00+00:00", "a", {"a.py": "1\n"})],
    )
    import subprocess
    env = {"GIT_AUTHOR_DATE": "2026-01-02T10:00:00+00:00", "GIT_COMMITTER_DATE": "2026-01-02T10:00:00+00:00",
           "GIT_AUTHOR_NAME": "Ana", "GIT_AUTHOR_EMAIL": "ana@x.com", "GIT_COMMITTER_NAME": "Ana",
           "GIT_COMMITTER_EMAIL": "ana@x.com"}
    import os
    env = {**os.environ, **env}
    subprocess.run(["git", "-C", str(repo), "checkout", "-q", "-b", "feat"], check=True)
    (repo / "f.py").write_text("f\n")
    subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", "feat", "--no-gpg-sign"], check=True, env=env)
    subprocess.run(["git", "-C", str(repo), "checkout", "-q", "main"], check=True)
    (repo / "g.py").write_text("g\n")
    subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", "main work", "--no-gpg-sign"], check=True, env=env)
    subprocess.run(["git", "-C", str(repo), "merge", "-q", "--no-ff", "--no-edit", "feat"], check=True, env=env)
    assert merge_count(repo, 2026, "HEAD") == 1
    assert merge_count(repo, 2025, "HEAD") == 0  # January merges are not last year's
    assert len(read_commits(repo, 2026)) == 3  # merge excluded


def test_is_shallow_false_for_local_repo(tmp_path):
    repo = make_repo(tmp_path / "r", [commit("Ana", "ana@x.com", "2026-01-01T10:00:00+00:00", "a", {"a.py": "1\n"})])
    assert is_shallow(repo) is False


def test_not_a_repo_raises(tmp_path):
    with pytest.raises(NotARepo):
        read_commits(tmp_path, 2026)


def test_read_commits_between_is_inclusive_on_author_local_dates(tmp_path):
    repo = make_repo(
        tmp_path / "r",
        [
            commit("Ana", "ana@x.com", "2026-03-31T23:50:00+02:00", "before", {"a.py": "1\n"}),
            commit("Ana", "ana@x.com", "2026-04-01T00:10:00+02:00", "first day", {"a.py": "2\n"}),
            commit("Bo", "bo@x.com", "2026-09-30T23:59:00-07:00", "last day", {"b.py": "1\n"}),
            commit("Bo", "bo@x.com", "2026-10-01T00:00:01-07:00", "after", {"b.py": "2\n"}),
        ],
    )
    got = [c.subject for c in read_commits_between(repo, date(2026, 4, 1), date(2026, 9, 30))]
    assert got == ["last day", "first day"]
    # a range across a year boundary works too
    assert len(read_commits_between(repo, date(2025, 12, 1), date(2026, 4, 1))) == 2
    # the year helper is the same thing for Jan 1 – Dec 31
    assert len(read_commits(repo, 2026)) == 4


def test_tags_between(tmp_path):
    repo = make_repo(
        tmp_path / "r",
        [
            commit("Ana", "ana@x.com", "2026-02-01T10:00:00+00:00", "a", {"a.py": "1\n"}, tags=["v1.0"]),
            commit("Ana", "ana@x.com", "2026-06-01T10:00:00+00:00", "b", {"a.py": "2\n"}, tags=["v1.1"]),
        ],
    )
    assert [t for t, _ in tags_between(repo, date(2026, 5, 1), date(2026, 12, 31))] == ["v1.1"]
    assert merge_count(repo, 2026, "HEAD") == 0


def test_git_calls_ignore_inherited_git_dir(tmp_path, monkeypatch):
    """Run from inside a git hook, GIT_DIR / GIT_INDEX_FILE point at the hook's repository, not the target."""
    repo = make_repo(tmp_path / "r", [commit("Ana", "ana@example.com", "2026-03-01T10:00:00+00:00", "one", {"a.py": "x\n"})])
    monkeypatch.setenv("GIT_DIR", str(tmp_path / "somewhere-else" / ".git"))
    monkeypatch.setenv("GIT_INDEX_FILE", str(tmp_path / "somewhere-else" / "index"))
    monkeypatch.setenv("GIT_WORK_TREE", str(tmp_path / "somewhere-else"))
    assert [c.subject for c in read_commits_between(repo, date(2026, 1, 1), date(2026, 12, 31))] == ["one"]
    assert is_shallow(repo) is False
