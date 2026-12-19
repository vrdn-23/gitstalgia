from datetime import datetime

import pytest

from gitstalgia.gitlog import Commit
from gitstalgia.identity import (
    DEFAULT_AI_PATTERNS,
    DEFAULT_BOT_PATTERNS,
    DEFAULT_CLASSIFIER,
    Classifier,
    Person,
    fnv1a32,
    resolve_people,
)


def c(name, email, subject="x", when="2026-01-01T10:00:00+00:00"):
    return Commit(sha="0" * 40, name=name, email=email.lower(), authored=datetime.fromisoformat(when),
                  committed=datetime.fromisoformat(when), parents=[], subject=subject, body="")


def test_fnv1a32_vectors():
    assert fnv1a32("") == "811c9dc5"
    assert fnv1a32("a") == "e40c292c"
    assert fnv1a32("foobar") == "bf9cf968"


def test_is_bot_defaults():
    yes = [("PyTorch MergeBot", "pytorchmergebot@users.noreply.github.com"),
           ("dependabot[bot]", "49699333+dependabot[bot]@users.noreply.github.com"),
           ("Test Fixer Bot", "noreply+2009336699865947@fb.com"),
           ("pytorchbot", "soumith+bot@pytorch.org"),
           ("github-actions", "github-actions@github.com")]
    no = [("Donald Tolley", "tolleybot@gmail.com"),
          ("Guipeng Zhang", "66985748+Bot1822@users.noreply.github.com"),
          ("Abbott Costello", "abbott@example.com"),
          ("Nick Hill", "nickhill123@gmail.com")]
    for n, e in yes:
        assert DEFAULT_CLASSIFIER.is_bot(n, e), (n, e)
    for n, e in no:
        assert not DEFAULT_CLASSIFIER.is_bot(n, e), (n, e)


def test_ai_label_groups_assistants():
    label = DEFAULT_CLASSIFIER.ai_label
    assert label("Claude Opus 5.5") == "Claude"
    assert label("Claude") == "Claude"
    assert label("Copilot") == "Copilot"
    assert label("OpenAI Codex") == "Codex"
    assert label("vllm-agent") == "vllm-agent"
    assert label("Nick Hill") is None
    assert label("Claudette Martin") is None
    # humans who share a first name with an assistant are people
    for human in ["Claude Martin", "Devin Smith", "Jules Dupont", "Gemini Patel", "Cursor Lee"]:
        assert label(human) is None, human
    assert label("Claude Martin", email="claude@anthropic.com") == "Claude"
    assert label("GitHub Copilot") == "Copilot"
    assert label("Claude Code") == "Claude"
    assert label("Claude Copilot") == "Claude"
    assert label("Copilot", email="175728472+Copilot@users.noreply.github.com") == "Copilot"


def test_classifier_from_custom_patterns():
    rules = Classifier.from_patterns(bots=["^robo"], ai=["^hal$"], exclude=["ghost@"])
    assert rules.is_bot("Robo Cop", "r@x.com") and not rules.is_bot("dependabot[bot]", "d@x.com")
    assert rules.ai_label("HAL") == "HAL" and rules.ai_label("Claude") is None
    assert rules.is_excluded("Secret", "ghost@x.com") and not rules.is_excluded("Ana", "ana@x.com")


def test_person_hashes_by_identity():
    a, b = Person(name="Ana"), Person(name="Ana")
    assert a != b and len({a, b}) == 2


def test_group_by_email_most_frequent_name():
    commits = [c("ana s", "ana@x.com"), c("Ana Silva", "ana@x.com"), c("Ana Silva", "ana@x.com"), c("Bo", "bo@x.com")]
    people, lookup = resolve_people(commits, {}, DEFAULT_CLASSIFIER)
    assert set(people) == {"Ana Silva", "Bo"}
    assert lookup["ana@x.com"].name == "Ana Silva"
    assert lookup["ana s"].name == "Ana Silva"
    assert "ana@x.com" in people["Ana Silva"].emails


@pytest.mark.parametrize(
    "commits, aliases, expected_people, merged",
    [
        pytest.param(
            [c("Jane Doe", "jane@new.com"), c("jdoe", "jane@old.com"), c("Bo", "bo@x.com")],
            {"Jane Doe": ["jane@old.com", "github:janedoe"]},
            {"Jane Doe", "Bo"}, {"jane@new.com", "jane@old.com", "github:janedoe", "jdoe"},
            id="emails-and-handle",
        ),
        pytest.param(
            [c("Jane Doe", "jane@new.com"), c("J. Doe", "other@corp.com")],
            {"Jane Doe": ["J. Doe"]},
            {"Jane Doe"}, {"jane@new.com", "other@corp.com", "j. doe"},
            id="by-name-without-email",
        ),
        pytest.param(
            [c("Jane Doe", "jane@new.com"), c("janedoe", "123+janedoe@users.noreply.github.com")],
            {"Jane Doe": ["github:janedoe"]},
            {"Jane Doe"}, {"github:janedoe", "123+janedoe@users.noreply.github.com"},
            id="noreply-handle-merges",
        ),
        pytest.param(
            [c("Wei Li", "wei.li@amd.com"), c("Wei Li", "wli@nvidia.com")],
            {"Wei Li (AMD)": ["wei.li@amd.com"]},
            {"Wei Li (AMD)", "Wei Li"}, {"wei.li@amd.com"},
            id="alias-splits-same-name-people",
        ),
        pytest.param(
            [c("Nikita Shulga", "2453524+malfet@users.noreply.github.com")],
            {},
            {"Nikita Shulga"}, {"github:malfet", "2453524+malfet@users.noreply.github.com"},
            id="noreply-email-yields-handle",
        ),
    ],
)
def test_aliases(commits, aliases, expected_people, merged):
    people, lookup = resolve_people(commits, aliases, DEFAULT_CLASSIFIER)
    assert set(people) == expected_people
    first = people[next(iter(aliases))] if aliases else people[next(iter(expected_people))]
    assert all(lookup[k] is first for k in merged), {k: lookup.get(k) for k in merged}
    assert merged <= first.keys()


def test_exclude_removes_person_and_bots_are_flagged():
    commits = [c("Ana", "ana@x.com"), c("dependabot[bot]", "dep@github.com"), c("Secret", "ghost@x.com")]
    rules = Classifier.from_patterns(DEFAULT_BOT_PATTERNS, DEFAULT_AI_PATTERNS, ["ghost@"])
    people, lookup = resolve_people(commits, {}, rules)
    assert "Secret" not in people and "ghost@x.com" not in lookup
    assert people["dependabot[bot]"].is_bot is True
    assert people["Ana"].is_bot is False


def test_ai_authors_are_not_people():
    commits = [c("Ana", "ana@x.com"), c("Claude", "noreply@anthropic.com"), c("vllm-agent", "agent@vllm.ai")]
    people, _ = resolve_people(commits, {}, DEFAULT_CLASSIFIER)
    assert people["Ana"].is_bot is False
    assert people["Claude"].is_bot is True and people["vllm-agent"].is_bot is True
