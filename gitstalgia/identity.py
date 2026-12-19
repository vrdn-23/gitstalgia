"""Fold commit authors into people: email grouping, aliases, bots, hashes."""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, field

from gitstalgia.gitlog import Commit

DEFAULT_BOT_PATTERNS: list[str] = [
    r"\[bot\]",
    r"\bbot\b",
    r"mergebot",
    r"updatebot",
    r"dependabot",
    r"renovate",
    r"github-actions",
    r"pre-commit-ci",
    r"copybara",
    r"^pytorchbot",
]


# Co-author (or author) identities that are AI assistants, not people.
# Anchored so that humans who share a first name ("Claude Martin", "Devin Smith") stay human.
_AI_LABELS: list[tuple[str, str | None]] = [
    (r"^claude(\s+(opus|sonnet|haiku|code|copilot|agent|\d).*)?$", "Claude"),
    (r"^(github\s+)?copilot$", "Copilot"),
    (r"^(openai\s+)?codex(\s+(cli|agent).*)?$", "Codex"),
    (r"^chatgpt$", "Codex"),
    (r"^cursor(\s+(agent|ai))?$", "Cursor"),
    (r"^devin(\s+ai)?$", "Devin"),
    (r"^(google\s+)?gemini(\s+(code|cli|assist).*)?$", "Gemini"),
    (r"^jules$", "Gemini"),
    (r"^aider$", "Aider"),
    (r"^windsurf$", "Windsurf"),
    (r"-agent$", None),  # vllm-agent, repo-agent … keep the raw name
]
_AI_LABEL_RES = [(re.compile(rx, re.IGNORECASE), label) for rx, label in _AI_LABELS]
DEFAULT_AI_PATTERNS: list[str] = [rx for rx, _ in _AI_LABELS]
# Email domains that identify an assistant regardless of the name it signs with.
AI_DOMAINS: dict[str, str] = {
    "anthropic.com": "Claude", "openai.com": "Codex", "cursor.com": "Cursor", "cursor.sh": "Cursor",
    "cognition.ai": "Devin", "devin.ai": "Devin", "aider.chat": "Aider",
    "codeium.com": "Windsurf", "windsurf.com": "Windsurf",
}


def _compile(patterns: Iterable[str]) -> tuple[re.Pattern[str], ...]:
    return tuple(re.compile(p, re.IGNORECASE) for p in patterns)


def _matches_any(patterns: tuple[re.Pattern[str], ...], *values: str | None) -> bool:
    return any(p.search(v) for p in patterns for v in values if v)


@dataclass(frozen=True)
class Classifier:
    """Compiled identity rules: who is a bot, who is an AI assistant, who is excluded entirely."""

    bots: tuple[re.Pattern[str], ...]
    ai: tuple[re.Pattern[str], ...]
    exclude: tuple[re.Pattern[str], ...]

    @classmethod
    def from_patterns(cls, bots: Iterable[str], ai: Iterable[str], exclude: Iterable[str]) -> Classifier:
        return cls(_compile(bots), _compile(ai), _compile(exclude))

    def is_bot(self, *values: str) -> bool:
        return _matches_any(self.bots, *values)

    def is_excluded(self, *values: str) -> bool:
        return _matches_any(self.exclude, *values)

    def ai_label(self, name: str, email: str | None = None) -> str | None:
        """A grouped label ("Claude", "Copilot", …) when this identity is an AI assistant, else None."""
        n = (name or "").strip()
        if email and "@" in email:
            domain = email.rsplit("@", 1)[1].lower()
            for d, label in AI_DOMAINS.items():
                if domain == d or domain.endswith("." + d):
                    return label
        if not _matches_any(self.ai, n):
            return None
        for rx, grouped in _AI_LABEL_RES:
            if rx.search(n):
                return grouped or n
        return n


DEFAULT_CLASSIFIER = Classifier.from_patterns(DEFAULT_BOT_PATTERNS, DEFAULT_AI_PATTERNS, [])


def fnv1a32(s: str) -> str:
    """FNV-1a 32-bit of the UTF-8 bytes of ``s`` as 8 lowercase hex chars.

    Mirrored in app.js so a viewer can type an email that is never embedded.
    """
    h = 0x811C9DC5
    for b in s.encode("utf-8"):
        h ^= b
        h = (h * 0x01000193) & 0xFFFFFFFF
    return f"{h:08x}"


@dataclass(eq=False)  # identity-hashed: a Person is a node, not a value
class Person:
    name: str
    emails: set[str] = field(default_factory=set)
    names: set[str] = field(default_factory=set)
    handles: set[str] = field(default_factory=set)
    is_bot: bool = False

    def absorb(self, other: Person) -> None:
        self.emails |= other.emails
        self.names |= other.names
        self.handles |= other.handles
        self.is_bot = self.is_bot or other.is_bot

    def keys(self) -> set[str]:
        return {e.lower() for e in self.emails} | {n.lower() for n in self.names} | {h.lower() for h in self.handles}


_GH_NOREPLY_RE = re.compile(r"^(?:\d+\+)?([A-Za-z0-9-]+)@users\.noreply\.github\.com$", re.IGNORECASE)


def github_handle(email: str) -> str | None:
    """``12345+handle@users.noreply.github.com`` → ``github:handle``."""
    m = _GH_NOREPLY_RE.match(email)
    return f"github:{m.group(1).lower()}" if m else None


def _display_name(names: Counter[str], email: str) -> str:
    if not names:
        return email.split("@")[0]
    best = max(names.items(), key=lambda kv: (kv[1], len(kv[0])))
    return best[0]


def resolve_people(
    commits: list[Commit], aliases: dict[str, list[str]], rules: Classifier
) -> tuple[dict[str, Person], dict[str, Person]]:
    """Return ``(people_by_display_name, lookup)``.

    ``lookup`` maps every lowercased email, lowercased name variant and
    ``github:handle`` to its Person. Excluded people are absent from both.
    """
    names_by_email: dict[str, Counter[str]] = defaultdict(Counter)
    for c in commits:
        names_by_email[c.email][c.name] += 1

    # One person per email to start with.
    persons: list[Person] = []
    for email, names in names_by_email.items():
        p = Person(name=_display_name(names, email), emails={email}, names=set(names))
        handle = github_handle(email)
        if handle:
            p.handles.add(handle)
        persons.append(p)

    # Configured aliases first: "Display Name" = ["email", "other name", "github:handle"].
    # They run before the name fold so an alias can also *split* two same-named people.
    def find(value: str) -> list[Person]:
        v = value.lower()
        return [p for p in persons if v in p.keys()]

    aliased: list[Person] = []
    for display, values in aliases.items():
        target = Person(name=display, names={display})
        for value in [display, *values]:
            for p in find(value):
                target.absorb(p)
                persons.remove(p)
            if value.lower().startswith("github:"):
                target.handles.add(value.lower())
            elif "@" in value:
                target.emails.add(value.lower())
            elif value != display:
                target.names.add(value)
        aliased.append(target)

    # Same display name (case-insensitive) → same person. People change
    # employers more often than two contributors share a full name.
    by_name: dict[str, Person] = {}
    merged: list[Person] = []
    for p in persons:
        key = p.name.lower()
        if key in by_name:
            by_name[key].absorb(p)
        else:
            by_name[key] = p
            merged.append(p)
    persons = merged + aliased

    people: dict[str, Person] = {}
    lookup: dict[str, Person] = {}
    for p in persons:
        if rules.is_excluded(*p.names, *p.emails):
            continue
        emails = p.emails or {""}  # an alias-only person may have no email yet
        p.is_bot = rules.is_bot(*p.names, *p.emails) or any(rules.ai_label(n, e) for n in p.names for e in emails)
        people[p.name] = p
        for k in p.keys():
            lookup[k] = p
    return people, lookup
