import subprocess

from conftest import commit, make_repo

from gitstalgia.cli import main


def test_version_flag(capsys):
    from importlib.metadata import version

    assert main(["--version"]) == 0
    assert capsys.readouterr().out.strip() == f"gitstalgia {version('gitstalgia')}"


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


def _six_commit_repo(tmp_path):
    return make_repo(
        tmp_path / "repo",
        [
            commit("Ana", "ana@x.com", "2026-01-05T09:00:00+01:00", "feat: start (#1)", {"src/app.py": "a\n"}),
            commit("Ana", "ana@x.com", "2026-02-06T22:30:00+01:00", "fix: late (#2)", {"src/app.py": "a\nb\n"}),
            commit("Bo", "bo@x.com", "2026-03-07T02:00:00-08:00", "[Perf] kernels", {"csrc/k.cu": "k\n"}),
            commit("Bo", "bo@x.com", "2026-04-08T12:00:00-08:00", "docs: guide", {"docs/g.md": "g\n"}),
            commit("Ana", "ana@x.com", "2026-05-09T15:00:00+01:00", "chore: tidy", {"src/app.py": "a\nb\nc\n"}),
            commit("dependabot[bot]", "49699333+dependabot[bot]@users.noreply.github.com", "2026-06-10T04:00:00+00:00",
                   "chore(deps): bump", {"requirements.txt": "x==1\n"}),
        ],
    )


def _embedded(path):
    from test_render import embedded_model
    html = path.read_text()
    return html, embedded_model(html)


def test_cli_end_to_end_writes_html(tmp_path, capsys):
    repo = _six_commit_repo(tmp_path)
    out = tmp_path / "out.html"
    assert main([str(repo), "--year", "2026", "--out", str(out)]) == 0
    html, data = _embedded(out)
    assert "<script src" not in html
    assert 'id="gitstalgia-data"' in html
    assert data["repo"]["commits"] == 5
    assert data["repo"]["bots"]["commits"] == 1
    assert [p["name"] for p in data["people"]] == ["Ana", "Bo"]
    assert data["meta"]["name"] == "repo"
    assert "Wrote" in capsys.readouterr().err


def test_cli_no_commits_in_year(tmp_path, capsys):
    repo = _six_commit_repo(tmp_path)
    out = tmp_path / "out.html"
    assert main([str(repo), "--year", "2019", "--out", str(out), "--quiet"]) == 2
    assert not out.exists()
    assert "No commits found in 2019 on HEAD" in capsys.readouterr().err


def test_cli_not_a_repo(tmp_path, capsys):
    assert main([str(tmp_path), "--year", "2026"]) == 1
    assert "not a git repository" in capsys.readouterr().err.lower()


def test_cli_json_dump_and_default_out_name(tmp_path, monkeypatch):
    repo = _six_commit_repo(tmp_path)
    monkeypatch.chdir(tmp_path)
    assert main([str(repo), "--year", "2026", "--name", "My Repo!", "--json", "model.json", "--quiet"]) == 0
    assert (tmp_path / "my-repo-2026.html").exists()
    import json
    model = json.loads((tmp_path / "model.json").read_text())
    assert model["meta"]["name"] == "My Repo!"


def test_cli_reads_repo_local_toml(tmp_path, monkeypatch):
    repo = _six_commit_repo(tmp_path)
    (repo / "gitstalgia.toml").write_text('[gitstalgia]\nname = "Configured"\nyear = 2026\n[privacy]\nshow_messages = false\n')
    monkeypatch.chdir(tmp_path)
    assert main([str(repo), "--quiet"]) == 0
    _, data = _embedded(tmp_path / "configured-2026.html")
    assert data["meta"]["name"] == "Configured"
    assert "subject" not in data["repo"]["busiest_day"]


def test_cli_render_from_json(tmp_path):
    import json
    model = {"meta": {"name": "FromJson", "year": 2026, "generated_at": "2026-12-18", "history_complete": True,
                      "show_messages": True, "paths": "dirs", "tool_version": "0.1.0"},
             "repo": {"commits": 1}, "people": []}
    src = tmp_path / "m.json"
    src.write_text(json.dumps(model))
    out = tmp_path / "o.html"
    assert main(["--from-json", str(src), "--out", str(out), "--quiet"]) == 0
    assert "<title>FromJson 2026</title>" in out.read_text()


def test_cli_bad_branch_and_missing_json_report_cleanly(tmp_path, capsys):
    repo = _six_commit_repo(tmp_path)
    assert main([str(repo), "--year", "2026", "--branch", "nope", "--quiet"]) == 1
    assert "nope" in capsys.readouterr().err
    assert main(["--from-json", str(tmp_path / "missing.json"), "--quiet"]) == 1
    assert "missing.json" in capsys.readouterr().err
    empty = tmp_path / "empty"
    empty.mkdir()
    import subprocess
    subprocess.run(["git", "-C", str(empty), "init", "-q"], check=True)
    assert main([str(empty), "--year", "2026", "--quiet"]) in (1, 2)
    assert "Traceback" not in capsys.readouterr().err


def test_cli_no_compress_embeds_plain_json(tmp_path):
    import json
    import re
    repo = _six_commit_repo(tmp_path)
    out = tmp_path / "plain.html"
    assert main([str(repo), "--year", "2026", "--out", str(out), "--no-compress", "--quiet"]) == 0
    m = re.search(r'<script type="application/json" id="gitstalgia-data">(.*?)</script>', out.read_text(), re.S)
    assert m and json.loads(m.group(1))["repo"]["commits"] == 5


def test_cli_since_until_range(tmp_path):
    repo = _six_commit_repo(tmp_path)
    out = tmp_path / "range.html"
    assert main([str(repo), "--since", "2026-02-01", "--until", "2026-04-30", "--out", str(out), "--quiet"]) == 0
    _, data = _embedded(out)
    assert data["repo"]["commits"] == 3  # Feb, Mar, Apr commits
    assert data["meta"]["period"] == "1 Feb – 30 Apr 2026"
    assert data["meta"]["range"] == {"start": "2026-02-01", "end": "2026-04-30"}


def test_cli_list_themes(capsys):
    assert main(["--list-themes"]) == 0
    out = capsys.readouterr().out
    assert out.startswith("wrapped") and "one-piece" in out and "Set sail" in out


def test_cli_unknown_theme_fails_with_list(tmp_path, capsys):
    repo = _six_commit_repo(tmp_path)
    assert main([str(repo), "--year", "2026", "--theme", "bogus", "--out", str(tmp_path / "x.html")]) == 1
    err = capsys.readouterr().err
    assert "bogus" in err and "terminal" in err


def test_cli_theme_flag_and_config(tmp_path, monkeypatch):
    repo = _six_commit_repo(tmp_path)
    out = tmp_path / "t.html"
    assert main([str(repo), "--year", "2026", "--theme", "terminal", "--out", str(out)]) == 0
    assert 'data-skin="terminal" data-engine="terminal"' in out.read_text()
    (repo / "gitstalgia.toml").write_text('[gitstalgia]\ntheme = "tarot"\n')
    assert main([str(repo), "--year", "2026", "--out", str(out)]) == 0
    assert 'data-skin="tarot"' in out.read_text()
    assert main([str(repo), "--year", "2026", "--theme", "arcade", "--out", str(out)]) == 0
    assert 'data-skin="arcade"' in out.read_text(), "flag beats config"


def test_cli_from_json_with_theme(tmp_path):
    repo = _six_commit_repo(tmp_path)
    j = tmp_path / "m.json"
    assert main([str(repo), "--year", "2026", "--out", str(tmp_path / "a.html"), "--json", str(j)]) == 0
    out = tmp_path / "b.html"
    assert main(["--from-json", str(j), "--theme", "broadsheet", "--out", str(out)]) == 0
    assert 'data-skin="broadsheet" data-engine="scroll"' in out.read_text()


def test_cli_from_json_backfills_persona_vars_for_old_models(tmp_path):
    import json

    repo = _six_commit_repo(tmp_path)
    j = tmp_path / "m.json"
    assert main([str(repo), "--year", "2026", "--out", str(tmp_path / "a.html"), "--json", str(j)]) == 0
    model = json.loads(j.read_text())
    for p in model["people"]:  # strip what a 0.1.x model lacks
        p["archetype"].pop("vars")
        p["time_persona"].pop("vars")
    j.write_text(json.dumps(model))
    out = tmp_path / "b.html"
    assert main(["--from-json", str(j), "--theme", "arcade", "--out", str(out)]) == 0
    _, data = _embedded(out)
    assert all("vars" in p["archetype"] and "vars" in p["time_persona"] for p in data["people"])
    assert data["people"][0]["archetype"]["vars"]["commits"] == data["people"][0]["commits"]


def test_cli_bad_theme_type_in_toml_reports_cleanly(tmp_path, capsys):
    repo = _six_commit_repo(tmp_path)
    (repo / "gitstalgia.toml").write_text("[gitstalgia]\ntheme = 7\n")
    assert main([str(repo), "--year", "2026", "--out", str(tmp_path / "x.html")]) == 1
    assert "unknown theme" in capsys.readouterr().err
