from datetime import UTC, date, datetime

import pytest
from conftest import commit, git, make_repo

from gitstalgia.config import DEFAULT_TAG_PATTERN
from gitstalgia.gitlog import (
    NotARepo,
    _unquote,
    first_seen,
    is_shallow,
    merge_count_between,
    read_commits_between,
    resolve_rename,
    tags_between,
)

YEAR = (date(2026, 1, 1), date(2026, 12, 31))


def read_2026(repo):
    return read_commits_between(repo, *YEAR)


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
    commits = read_2026(repo)
    assert [c.subject for c in commits] == ["summer", "new year"]  # newest first, as git log


def test_author_local_hour_uses_offset(tmp_path):
    repo = make_repo(
        tmp_path / "r",
        [commit("Ana", "ana@x.com", "2026-03-01T23:00:00+05:30", "late", {"a.py": "1\n"})],
    )
    (c,) = read_2026(repo)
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
    newest = read_2026(repo)[0]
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
    (c,) = read_2026(repo)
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


def test_merge_count(tmp_path):
    day2 = "2026-01-02T10:00:00+00:00"
    repo = make_repo(
        tmp_path / "r",
        [
            commit("Ana", "ana@x.com", "2026-01-01T10:00:00+00:00", "a", {"a.py": "1\n"}),
            commit("Ana", "ana@x.com", day2, "feat", {"f.py": "f\n"}, branch="feat"),
            commit("Ana", "ana@x.com", day2, "main work", {"g.py": "g\n"}),
            commit("Ana", "ana@x.com", day2, "merge", merge_from="feat"),
        ],
    )
    assert merge_count_between(repo, *YEAR) == 1
    assert merge_count_between(repo, date(2025, 1, 1), date(2025, 12, 31)) == 0  # January merges are not last year's
    assert len(read_2026(repo)) == 3  # merge excluded


def test_is_shallow_false_for_local_repo(tmp_path):
    repo = make_repo(tmp_path / "r", [commit("Ana", "ana@x.com", "2026-01-01T10:00:00+00:00", "a", {"a.py": "1\n"})])
    assert is_shallow(repo) is False


def test_not_a_repo_raises(tmp_path):
    with pytest.raises(NotARepo):
        read_2026(tmp_path)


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


def test_tags_between_filters_release_looking_names_and_dates(tmp_path):
    repo = make_repo(
        tmp_path / "r",
        [
            commit("Ana", "ana@x.com", "2025-11-01T10:00:00+00:00", "a", {"a.py": "1\n"}, tags=["v0.9"]),
            commit("Ana", "ana@x.com", "2026-02-01T10:00:00+00:00", "b", {"a.py": "2\n"},
                   tags=["v1.0", "v1.0.1", "viable/strict/1767306334", "ciflow/trunk/123", "2.3.0rc1", "nightly"]),
            commit("Ana", "ana@x.com", "2026-06-01T10:00:00+00:00", "c", {"a.py": "3\n"}, tags=["v1.1"]),
        ],
    )
    tags = tags_between(repo, *YEAR, DEFAULT_TAG_PATTERN)
    assert sorted(t for t, _ in tags) == ["2.3.0rc1", "v1.0", "v1.0.1", "v1.1"]
    assert all(d.year == 2026 for _, d in tags)
    assert len(tags_between(repo, *YEAR, ".*")) == 7
    assert [t for t, _ in tags_between(repo, date(2026, 5, 1), date(2026, 12, 31), DEFAULT_TAG_PATTERN)] == ["v1.1"]
    assert merge_count_between(repo, *YEAR) == 0


def test_git_calls_ignore_inherited_git_dir(tmp_path, monkeypatch):
    """Run from inside a git hook, GIT_DIR / GIT_INDEX_FILE point at the hook's repository, not the target."""
    repo = make_repo(tmp_path / "r", [commit("Ana", "ana@example.com", "2026-03-01T10:00:00+00:00", "one", {"a.py": "x\n"})])
    monkeypatch.setenv("GIT_DIR", str(tmp_path / "somewhere-else" / ".git"))
    monkeypatch.setenv("GIT_INDEX_FILE", str(tmp_path / "somewhere-else" / "index"))
    monkeypatch.setenv("GIT_WORK_TREE", str(tmp_path / "somewhere-else"))
    assert [c.subject for c in read_commits_between(repo, date(2026, 1, 1), date(2026, 12, 31))] == ["one"]
    assert is_shallow(repo) is False


def test_unquote_decodes_c_quoted_utf8_paths():
    assert _unquote('"caf\\303\\251.py"') == "café.py"
    assert _unquote("plain/path.py") == "plain/path.py"
    assert _unquote('"broken\\999"') == "broken\\999"


def test_is_shallow_true_for_depth_one_clone(tmp_path):
    src = make_repo(tmp_path / "src", [
        commit("Ana", "ana@x.com", "2026-01-01T10:00:00+00:00", "a", {"a.py": "1\n"}),
        commit("Ana", "ana@x.com", "2026-01-02T10:00:00+00:00", "b", {"a.py": "2\n"}),
    ])
    dst = tmp_path / "shallow"
    git(tmp_path, "clone", "-q", "--depth", "1", f"file://{src}", str(dst))
    assert is_shallow(dst) is True
    assert is_shallow(src) is False


def test_branch_cannot_smuggle_git_options(tmp_path):
    """A repo-local gitstalgia.toml sets branch; it must be a revision, never an option like --output."""
    repo = make_repo(tmp_path / "r", [commit("Ana", "ana@x.com", "2026-03-01T10:00:00+00:00", "one", {"a.py": "x\n"})])
    target = tmp_path / "smuggled.txt"
    with pytest.raises(RuntimeError):
        read_commits_between(repo, *YEAR, branch=f"--output={target}")
    with pytest.raises(RuntimeError):
        merge_count_between(repo, *YEAR, branch=f"--output={target}")
    with pytest.raises(RuntimeError):
        first_seen(repo, branch=f"--output={target}")
    assert not target.exists()
