import subprocess

from gitstalgia.cli import main

from conftest import commit, make_repo


def test_version_flag(capsys):
    assert main(["--version"]) == 0
    assert capsys.readouterr().out.strip() == "gitstalgia 0.1.0"


def test_make_repo_fixture_dates(tmp_path):
    repo = make_repo(
        tmp_path / "r",
        [
            commit("Ana", "ana@example.com", "2026-02-03T09:15:00+01:00", "first", {"a.py": "x = 1\n"}),
            commit("Bo", "bo@example.com", "2026-07-04T23:45:00-07:00", "second", {"b.rs": "fn main(){}\n"}),
        ],
    )
    out = subprocess.run(
        ["git", "-C", str(repo), "log", "--reverse", "--format=%aI"], capture_output=True, text=True, check=True
    ).stdout.split()
    assert out == ["2026-02-03T09:15:00+01:00", "2026-07-04T23:45:00-07:00"]
