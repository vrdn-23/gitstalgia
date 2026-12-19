from datetime import datetime

from gitstalgia.gitlog import Commit
from gitstalgia.identity import DEFAULT_AI_PATTERNS, DEFAULT_BOT_PATTERNS, ai_label, fnv1a32, is_bot, resolve_people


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
        assert is_bot(n, e, DEFAULT_BOT_PATTERNS), (n, e)
    for n, e in no:
        assert not is_bot(n, e, DEFAULT_BOT_PATTERNS), (n, e)


def test_group_by_email_most_frequent_name():
    commits = [c("ana s", "ana@x.com"), c("Ana Silva", "ana@x.com"), c("Ana Silva", "ana@x.com"), c("Bo", "bo@x.com")]
    people, lookup = resolve_people(commits, aliases={}, bot_patterns=DEFAULT_BOT_PATTERNS, exclude=[])
    assert set(people) == {"Ana Silva", "Bo"}
    assert lookup["ana@x.com"].name == "Ana Silva"
    assert lookup["ana s"].name == "Ana Silva"
    assert "ana@x.com" in people["Ana Silva"].emails


def test_alias_merges_emails_and_handles():
    commits = [c("Jane Doe", "jane@new.com"), c("jdoe", "jane@old.com"), c("Bo", "bo@x.com")]
    aliases = {"Jane Doe": ["jane@old.com", "github:janedoe"]}
    people, lookup = resolve_people(commits, aliases=aliases, bot_patterns=DEFAULT_BOT_PATTERNS, exclude=[])
    assert set(people) == {"Jane Doe", "Bo"}
    jane = people["Jane Doe"]
    assert jane.emails == {"jane@new.com", "jane@old.com"}
    assert "github:janedoe" in jane.handles
    assert lookup["github:janedoe"] is jane
    assert lookup["jdoe"] is jane


def test_alias_by_name_merges_without_email():
    commits = [c("Jane Doe", "jane@new.com"), c("J. Doe", "other@corp.com")]
    people, _ = resolve_people(commits, aliases={"Jane Doe": ["J. Doe"]}, bot_patterns=[], exclude=[])
    assert set(people) == {"Jane Doe"}
    assert people["Jane Doe"].emails == {"jane@new.com", "other@corp.com"}


def test_exclude_removes_person_and_bots_are_flagged():
    commits = [c("Ana", "ana@x.com"), c("dependabot[bot]", "dep@github.com"), c("Secret", "ghost@x.com")]
    people, lookup = resolve_people(commits, aliases={}, bot_patterns=DEFAULT_BOT_PATTERNS, exclude=["ghost@"])
    assert "Secret" not in people and "ghost@x.com" not in lookup
    assert people["dependabot[bot]"].is_bot is True
    assert people["Ana"].is_bot is False


def test_ai_label_groups_assistants():
    assert ai_label("Claude Opus 5.5", DEFAULT_AI_PATTERNS) == "Claude"
    assert ai_label("Claude", DEFAULT_AI_PATTERNS) == "Claude"
    assert ai_label("Copilot", DEFAULT_AI_PATTERNS) == "Copilot"
    assert ai_label("OpenAI Codex", DEFAULT_AI_PATTERNS) == "Codex"
    assert ai_label("vllm-agent", DEFAULT_AI_PATTERNS) == "vllm-agent"
    assert ai_label("Nick Hill", DEFAULT_AI_PATTERNS) is None
    assert ai_label("Claudette Martin", DEFAULT_AI_PATTERNS) is None
    # humans who share a first name with an assistant are people
    for human in ["Claude Martin", "Devin Smith", "Jules Dupont", "Gemini Patel", "Cursor Lee"]:
        assert ai_label(human, DEFAULT_AI_PATTERNS) is None, human
    assert ai_label("Claude Martin", DEFAULT_AI_PATTERNS, email="claude@anthropic.com") == "Claude"
    assert ai_label("GitHub Copilot", DEFAULT_AI_PATTERNS) == "Copilot"
    assert ai_label("Claude Code", DEFAULT_AI_PATTERNS) == "Claude"
    assert ai_label("Claude Copilot", DEFAULT_AI_PATTERNS) == "Claude"
    assert ai_label("Copilot", DEFAULT_AI_PATTERNS, email="175728472+Copilot@users.noreply.github.com") == "Copilot"


def test_ai_authors_are_not_people():
    commits = [c("Ana", "ana@x.com"), c("Claude", "noreply@anthropic.com"), c("vllm-agent", "agent@vllm.ai")]
    people, _ = resolve_people(commits, aliases={}, bot_patterns=DEFAULT_BOT_PATTERNS, exclude=[])
    assert people["Ana"].is_bot is False
    assert people["Claude"].is_bot is True and people["vllm-agent"].is_bot is True


def test_alias_github_handle_merges_noreply_person():
    commits = [c("Jane Doe", "jane@new.com"), c("janedoe", "123+janedoe@users.noreply.github.com")]
    people, lookup = resolve_people(commits, aliases={"Jane Doe": ["github:janedoe"]}, bot_patterns=[], exclude=[])
    assert set(people) == {"Jane Doe"}
    assert lookup["github:janedoe"] is people["Jane Doe"]


def test_alias_can_split_same_name_people():
    commits = [c("Wei Li", "wei.li@amd.com"), c("Wei Li", "wli@nvidia.com")]
    people, _ = resolve_people(commits, aliases={"Wei Li (AMD)": ["wei.li@amd.com"]}, bot_patterns=[], exclude=[])
    assert set(people) == {"Wei Li (AMD)", "Wei Li"}
    assert people["Wei Li"].emails == {"wli@nvidia.com"}


def test_github_noreply_email_yields_handle():
    commits = [c("Nikita Shulga", "2453524+malfet@users.noreply.github.com"), c("Jane", "jane@users.noreply.github.com")]
    people, lookup = resolve_people(commits, aliases={}, bot_patterns=[], exclude=[])
    assert lookup["github:malfet"] is people["Nikita Shulga"]
    assert lookup["github:jane"] is people["Jane"]
    assert "github:malfet" in people["Nikita Shulga"].handles
