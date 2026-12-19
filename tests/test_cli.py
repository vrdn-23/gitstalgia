import json
import re
import shutil

import pytest
from conftest import embedded_model, git, tiny_model

from gitstalgia.cli import EXIT_NO_COMMITS, EXIT_NOT_A_REPO, EXIT_OK, EXIT_USAGE, main


def _embedded(path):
    html = path.read_text()
    return html, embedded_model(html)


def _json(tmp_path, model) -> str:
    src = tmp_path / "m.json"
    src.write_text(json.dumps(model))
    return str(src)


def test_cli_end_to_end_writes_html(six_commit_repo, tmp_path, capsys):
    out = tmp_path / "out.html"
    assert main([str(six_commit_repo), "--year", "2026", "--out", str(out)]) == EXIT_OK
    html, data = _embedded(out)
    assert "<script src" not in html
    assert 'id="gitstalgia-data"' in html
    assert data["repo"]["commits"] == 5
    assert data["repo"]["bots"]["commits"] == 1
    assert [p["name"] for p in data["people"]] == ["Ana", "Bo"]
    assert data["meta"]["name"] == "repo"
    assert "Wrote" in capsys.readouterr().err


def test_cli_no_commits_in_year(six_commit_repo, tmp_path, capsys):
    out = tmp_path / "out.html"
    assert main([str(six_commit_repo), "--year", "2019", "--out", str(out), "--quiet"]) == EXIT_NO_COMMITS
    assert not out.exists()
    assert "No commits found in 2019 on HEAD" in capsys.readouterr().err


def test_cli_not_a_repo(tmp_path, capsys):
    assert main([str(tmp_path), "--year", "2026"]) == EXIT_NOT_A_REPO
    assert "not a git repository" in capsys.readouterr().err.lower()


def test_cli_git_failures_are_reported_cleanly(six_commit_repo, tmp_path, capsys):
    assert main([str(six_commit_repo), "--year", "2026", "--branch", "nope", "--quiet"]) == EXIT_NOT_A_REPO
    assert "nope" in capsys.readouterr().err
    empty = tmp_path / "empty"
    empty.mkdir()
    git(empty, "init", "-q")
    assert main([str(empty), "--year", "2026", "--quiet"]) == EXIT_NOT_A_REPO
    assert "Traceback" not in capsys.readouterr().err


def test_cli_json_dump_and_default_out_name(six_commit_repo, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert main([str(six_commit_repo), "--year", "2026", "--name", "My Repo!", "--json", "model.json", "--quiet"]) == EXIT_OK
    assert (tmp_path / "my-repo-2026.html").exists()
    model = json.loads((tmp_path / "model.json").read_text())
    assert model["meta"]["name"] == "My Repo!"


def test_cli_reads_repo_local_toml(six_commit_repo, tmp_path, monkeypatch):
    repo = shutil.copytree(six_commit_repo, tmp_path / "repo")
    (repo / "gitstalgia.toml").write_text('[gitstalgia]\nname = "Configured"\nyear = 2026\n[privacy]\nshow_messages = false\n')
    monkeypatch.chdir(tmp_path)
    assert main([str(repo), "--quiet"]) == EXIT_OK
    _, data = _embedded(tmp_path / "configured-2026.html")
    assert data["meta"]["name"] == "Configured"
    assert "subject" not in data["repo"]["busiest_day"]


def test_cli_theme_flag_beats_config(six_commit_repo, tmp_path):
    repo = shutil.copytree(six_commit_repo, tmp_path / "repo")
    (repo / "gitstalgia.toml").write_text('[gitstalgia]\ntheme = "tarot"\n')
    out = tmp_path / "t.html"
    assert main([str(repo), "--year", "2026", "--out", str(out), "--quiet"]) == EXIT_OK
    assert 'data-skin="tarot" data-engine="stories"' in out.read_text()
    assert main([str(repo), "--year", "2026", "--theme", "terminal", "--out", str(out), "--quiet"]) == EXIT_OK
    assert 'data-skin="terminal" data-engine="terminal"' in out.read_text()


def test_cli_since_until_range(six_commit_repo, tmp_path):
    out = tmp_path / "range.html"
    assert main([str(six_commit_repo), "--since", "2026-02-01", "--until", "2026-04-30", "--out", str(out), "--quiet"]) == EXIT_OK
    _, data = _embedded(out)
    assert data["repo"]["commits"] == 3  # Feb, Mar, Apr commits
    assert data["meta"]["range"] == {"start": "2026-02-01", "end": "2026-04-30"}


def test_cli_default_out_name_for_a_range(six_commit_repo, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert main([str(six_commit_repo), "--since", "2026-02-01", "--until", "2026-04-30", "--quiet"]) == EXIT_OK
    assert (tmp_path / "repo-2026-02-01-2026-04-30.html").exists()


def test_cli_list_themes(capsys):
    assert main(["--list-themes"]) == EXIT_OK
    out = capsys.readouterr().out
    assert out.startswith("wrapped") and "one-piece" in out and "Set sail" in out


@pytest.mark.parametrize(
    "args, toml, needle",
    [
        pytest.param(["--theme", "bogus"], None, "bogus", id="unknown-theme-flag"),
        pytest.param([], "[gitstalgia]\ntheme = 7\n", "unknown theme", id="theme-not-a-string"),
        pytest.param([], '[privacy]\npaths = "files"\n', "privacy.paths", id="paths-files-mode"),
        pytest.param([], '[gitstalgia]\nsince = "yesterday"\n', "since", id="bad-date"),
        pytest.param(["--from-json", "missing.json"], None, "missing.json", id="missing-json"),
    ],
)
def test_cli_usage_errors(tmp_path, capsys, monkeypatch, args, toml, needle):
    monkeypatch.chdir(tmp_path)
    if toml:
        (tmp_path / "gitstalgia.toml").write_text(toml)
    argv = args if "--from-json" in args else [str(tmp_path), "--year", "2026", *args]
    assert main([*argv, "--quiet"]) == EXIT_USAGE
    err = capsys.readouterr().err
    assert needle in err and "Traceback" not in err
    assert not list(tmp_path.glob("*.html"))


def test_cli_no_compress_embeds_plain_json(tmp_path):
    out = tmp_path / "plain.html"
    assert main(["--from-json", _json(tmp_path, tiny_model()), "--out", str(out), "--no-compress", "--quiet"]) == EXIT_OK
    m = re.search(r'<script type="application/json" id="gitstalgia-data">(.*?)</script>', out.read_text(), re.S)
    assert m and json.loads(m.group(1))["repo"]["commits"] == 1


def test_cli_from_json_with_theme(six_commit_repo, tmp_path):
    j = tmp_path / "m.json"
    assert main([str(six_commit_repo), "--year", "2026", "--out", str(tmp_path / "a.html"), "--json", str(j), "--quiet"]) == EXIT_OK
    out = tmp_path / "b.html"
    assert main(["--from-json", str(j), "--theme", "broadsheet", "--out", str(out), "--quiet"]) == EXIT_OK
    html = out.read_text()
    assert 'data-skin="broadsheet" data-engine="scroll"' in html
    assert "<title>repo 2026</title>" in html


def test_cli_from_json_renders_models_without_vars(six_commit_repo, tmp_path):
    """Models written by 0.1.x carry archetypes without template vars; the page falls back to their copy."""
    j = tmp_path / "m.json"
    assert main([str(six_commit_repo), "--year", "2026", "--out", str(tmp_path / "a.html"), "--json", str(j), "--quiet"]) == EXIT_OK
    model = json.loads(j.read_text())
    for p in model["people"]:
        p["archetype"].pop("vars")
        p["time_persona"].pop("vars")
    out = tmp_path / "b.html"
    assert main(["--from-json", _json(tmp_path, model), "--theme", "arcade", "--out", str(out), "--quiet"]) == EXIT_OK
    _, data = _embedded(out)
    assert data["people"] == model["people"]


def test_cli_json_roundtrip_renders_identically(six_commit_repo, tmp_path):
    j, a, b = tmp_path / "m.json", tmp_path / "a.html", tmp_path / "b.html"
    assert main([str(six_commit_repo), "--year", "2026", "--out", str(a), "--json", str(j), "--quiet"]) == EXIT_OK
    assert main(["--from-json", str(j), "--out", str(b), "--quiet"]) == EXIT_OK
    assert a.read_text() == b.read_text()


def test_cli_bad_flag_exits_with_usage_code(capsys):
    with pytest.raises(SystemExit) as e:
        main(["--bogus"])
    assert e.value.code == EXIT_USAGE
    assert "usage:" in capsys.readouterr().err


def test_cli_pipeline_errors_are_not_reported_as_bad_config(six_commit_repo, tmp_path, monkeypatch):
    def boom(*a, **k):
        raise OSError("disk on fire")
    monkeypatch.setattr("gitstalgia.cli.analyse", boom)
    with pytest.raises(OSError, match="disk on fire"):
        main([str(six_commit_repo), "--year", "2026", "--out", str(tmp_path / "x.html"), "--quiet"])


def test_cli_unwritable_out_is_reported_cleanly(tmp_path, capsys):
    out = tmp_path / "not-a-dir" / "x.html"
    (tmp_path / "not-a-dir").write_text("a file, not a directory")
    assert main(["--from-json", _json(tmp_path, tiny_model()), "--out", str(out), "--quiet"]) == EXIT_USAGE
    err = capsys.readouterr().err
    assert "x.html" in err and "Traceback" not in err


def test_cli_missing_git_binary_is_a_git_failure(six_commit_repo, tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("PATH", str(tmp_path))  # no git here
    assert main([str(six_commit_repo), "--year", "2026", "--out", str(tmp_path / "x.html"), "--quiet"]) == EXIT_NOT_A_REPO
    err = capsys.readouterr().err
    assert "git executable not found" in err and "is not a git repository" not in err
