from gitstalgia.langs import language_of, top_dir
from gitstalgia.textstats import (
    classify_type,
    extract_trailers,
    has_emoji,
    pr_number,
    top_words,
    trailer_identity,
)


def test_classify_type_conventional_and_tags():
    cases = {
        "feat: add thing": "feat",
        "feat(api)!: breaking": "feat",
        "fix(docker): entrypoint": "fix",
        "docs: typo": "docs",
        "refactor: split": "refactor",
        "test: cover": "test",
        "perf: faster": "perf",
        "ci: cache": "ci",
        "chore: bump": "chore",
        "[Bugfix] Handle None (#12)": "fix",
        "[Perf] Faster kernels": "perf",
        "[CI] Skip flaky": "ci",
        "[Doc] Update readme": "docs",
        "[Docs] Update readme": "docs",
        "[Test] add test": "test",
        "[Tests] add test": "test",
        "[Refactor] move": "refactor",
        "[Feature] new": "feat",
        "[Feat] new": "feat",
        "Revert \"[inductor] thing\" (#123)": "revert",
        "Fix typo in README": "fix",
        "[ROCm] fix build": "fix",
        "Hotfix for crash": "fix",
        "[dynamo] Support lists": "other",
        "Update Metamates merge rule (#210317)": "other",
    }
    for subject, expected in cases.items():
        assert classify_type(subject) == expected, subject


def test_pr_number():
    assert pr_number("[Model] Rename X (#75716)") == 75716
    assert pr_number("fix: thing (#12)") == 12
    assert pr_number("no pr here") is None
    assert pr_number("mentions (#12) early") is None


def test_extract_trailers_pytorch_and_vllm():
    body = (
        "Summary: stuff\n\nPull Request resolved: https://github.com/pytorch/pytorch/pull/209196\n"
        "Approved by: https://github.com/williamwen42, https://github.com/jansel\n"
        "Reviewed By: izaitsevfb\n"
        "Co-authored-by: Bo Li <bo@x.com>\n"
        "Signed-off-by: Nick Hill <nickhill123@gmail.com>\n"
    )
    t = extract_trailers(body)
    assert t["approved-by"] == ["github:williamwen42", "github:jansel"]
    assert t["reviewed-by"] == ["izaitsevfb"]
    assert t["co-authored-by"] == ["Bo Li <bo@x.com>"]
    assert t["signed-off-by"] == ["Nick Hill <nickhill123@gmail.com>"]
    assert "summary" not in t


def test_extract_trailers_case_insensitive_and_absent():
    t = extract_trailers("Co-Authored-By: A <a@x.com>\nco-authored-by: B <b@x.com>")
    assert t["co-authored-by"] == ["A <a@x.com>", "B <b@x.com>"]
    assert extract_trailers("") == {}


def test_trailer_identity():
    assert trailer_identity("Bo Li <bo@X.com>") == ("Bo Li", "bo@x.com")
    assert trailer_identity("github:janedoe") == ("github:janedoe", None)
    assert trailer_identity("izaitsevfb") == ("izaitsevfb", None)
    assert trailer_identity("Copilot <175728472+Copilot@users.noreply.github.com>")[0] == "Copilot"


def test_top_words_strips_tags_numbers_and_stopwords():
    subjects = [
        "[Bugfix] Fix the crash when loading (#12)",
        "fix: crash on startup",
        "Add support for Crash dumps",
        "Update the README to 2.0",
    ]
    words = dict(top_words(subjects, 10))
    assert words["crash"] == 3
    assert "the" not in words and "for" not in words and "when" not in words
    assert "bugfix" not in words and "12" not in words and "2.0" not in words
    assert "fix" in words and "add" in words and "update" in words


def test_has_emoji():
    assert has_emoji("🎉 release")
    assert not has_emoji("plain text (#12)")


def test_language_of_and_top_dir():
    assert language_of("vllm/x.py") == "Python"
    assert language_of("src/main.rs") == "Rust"
    assert language_of("csrc/k.cu") == "CUDA"
    assert language_of("csrc/k.cuh") == "CUDA"
    assert language_of("aten/src/x.cpp") == "C++"
    assert language_of("a/b.h") == "C++"
    assert language_of("x.c") == "C"
    assert language_of("ui/a.tsx") == "TypeScript"
    assert language_of("ui/a.mjs") == "JavaScript"
    assert language_of("README.md") == "Docs"
    assert language_of("docs/a.rst") == "Docs"
    assert language_of(".github/workflows/ci.yml") == "Config"
    assert language_of("pyproject.toml") == "Config"
    assert language_of("run.sh") == "Shell"
    assert language_of("CMakeLists.txt") == "CMake"
    assert language_of("docker/Dockerfile") == "Docker"
    assert language_of("Dockerfile.cuda") == "Docker"
    assert language_of("proto/x.proto") == "Protobuf"
    assert language_of("notes.txt") is None
    assert language_of("Cargo.lock") is None
    assert language_of("LICENSE") is None
    assert top_dir("vllm/model_executor/x.py") == "vllm"
    assert top_dir("vllm/model_executor/x.py", depth=2) == "vllm/model_executor"
    assert top_dir("vllm/x.py", depth=2) == "vllm"
    assert top_dir("setup.py") == "(root)"
