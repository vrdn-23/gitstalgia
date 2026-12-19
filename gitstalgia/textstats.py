"""Commit-message statistics: types, PR numbers, trailers, vocabulary."""
from __future__ import annotations

import re
from collections import Counter
from collections.abc import Iterable

TYPES = ("feat", "fix", "docs", "refactor", "test", "perf", "ci", "chore", "revert", "other")

_CONVENTIONAL_RE = re.compile(r"^(?P<type>[a-zA-Z]+)(?:\([^)]*\))?!?:\s")
_TAG_RE = re.compile(r"^\s*\[(?P<tag>[^\]]+)\]")
_PR_RE = re.compile(r"\(#(\d+)\)\s*$")
_TAGS_ANYWHERE_RE = re.compile(r"\[[^\]]*\]")
_PR_ANYWHERE_RE = re.compile(r"\(#\d+\)")
_WORD_RE = re.compile(r"[a-z][a-z0-9_'-]*", re.IGNORECASE)
_TRAILER_RE = re.compile(r"^(?P<key>[A-Za-z][A-Za-z -]*?)\s*:\s*(?P<value>.+?)\s*$")
_GITHUB_URL_RE = re.compile(r"https?://github\.com/([A-Za-z0-9-]+)")
_EMOJI_RE = re.compile(
    "[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F1E6-\U0001F1FF\U00002B50\U00002705\U0000274C]"
)

_CONVENTIONAL_MAP = {
    "feat": "feat", "feature": "feat",
    "fix": "fix", "bugfix": "fix", "hotfix": "fix",
    "docs": "docs", "doc": "docs",
    "refactor": "refactor", "refactoring": "refactor",
    "test": "test", "tests": "test",
    "perf": "perf", "performance": "perf",
    "ci": "ci", "build": "ci",
    "chore": "chore", "deps": "chore", "style": "chore",
    "revert": "revert",
}
_TAG_MAP = {
    "bugfix": "fix", "bug": "fix", "fix": "fix", "hotfix": "fix",
    "perf": "perf", "performance": "perf",
    "ci": "ci", "build": "ci",
    "doc": "docs", "docs": "docs", "documentation": "docs",
    "test": "test", "tests": "test", "testing": "test",
    "refactor": "refactor", "cleanup": "refactor",
    "feature": "feat", "feat": "feat",
    "chore": "chore", "misc": "chore", "deps": "chore",
    "revert": "revert",
}
_FIX_WORDS = {"fix", "fixes", "fixed", "fixing", "bugfix", "hotfix"}

TRAILER_KEYS = {
    "co-authored-by", "reviewed-by", "approved-by", "signed-off-by",
    "tested-by", "acked-by", "suggested-by", "reported-by",
}

STOPWORDS = set(
    """
    a an the and or but if then else of to in on at by for with from into onto over under
    as is are was were be been being am do does did done doing have has had having
    it its it's this that these those there here their they them he she his her we us our you your
    i me my mine not no nor so than too very can could should would will shall may might must
    also just only even still yet about after before during while when where which who whom whose why how
    all any both each few more most other some such own same via per vs versus etc eg ie
    one two first second new old now out up down off again further once
    use used using uses make makes made making get gets got getting set sets setting
    allow allows allowed let lets ensure ensures avoid avoids
    some something anything nothing
    pr prs re x y z
    """.split()
)
# Conventional type tokens are shown separately; keep "fix"/"add"/"update" since they are the fun vocabulary.
_TYPE_TOKENS = {"feat", "docs", "refactor", "perf", "ci", "chore", "bugfix", "misc"}


def classify_type(subject: str) -> str:
    s = subject.strip()
    if s.lower().startswith("revert"):
        return "revert"
    m = _CONVENTIONAL_RE.match(s)
    if m:
        t = _CONVENTIONAL_MAP.get(m.group("type").lower())
        if t:
            return t
    # Walk leading [Tag] groups; the first that maps wins (e.g. "[ROCm][Bugfix] ...").
    rest = s
    while True:
        tm = _TAG_RE.match(rest)
        if not tm:
            break
        t = _TAG_MAP.get(tm.group("tag").strip().lower())
        if t:
            return t
        rest = rest[tm.end():]
    words = [w.lower().strip(":,.!") for w in rest.split()[:4]]
    if any(w in _FIX_WORDS for w in words):
        return "fix"
    return "other"


def pr_number(subject: str) -> int | None:
    m = _PR_RE.search(subject)
    return int(m.group(1)) if m else None


def extract_trailers(body: str) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for line in body.splitlines():
        m = _TRAILER_RE.match(line)
        if not m:
            continue
        key = m.group("key").strip().lower().replace(" ", "-")
        if key not in TRAILER_KEYS:
            continue
        value = m.group("value")
        if "github.com/" in value:
            handles = [f"github:{h}" for h in _GITHUB_URL_RE.findall(value)]
            out.setdefault(key, []).extend(handles)
        else:
            out.setdefault(key, []).append(value.strip())
    return out


def trailer_identity(value: str) -> tuple[str, str | None]:
    """"Name <email>" → ("Name", "email"); handles pass through."""
    v = value.strip()
    if v.endswith(">") and "<" in v:
        name, _, email = v[:-1].rpartition("<")
        return name.strip() or email.strip().lower(), email.strip().lower()
    return v, None


def clean_subject(subject: str) -> str:
    s = _TAGS_ANYWHERE_RE.sub(" ", subject)
    s = _PR_ANYWHERE_RE.sub(" ", s)
    s = _CONVENTIONAL_RE.sub(" ", s.strip() + " ")
    return s


def words_of(subject: str) -> list[str]:
    words = []
    for w in _WORD_RE.findall(clean_subject(subject)):
        w = w.lower().strip("'-_")
        if len(w) < 3 or w in STOPWORDS or w in _TYPE_TOKENS:
            continue
        words.append(w)
    return words


def top_words(subjects: Iterable[str], n: int) -> list[tuple[str, int]]:
    counter: Counter[str] = Counter()
    for s in subjects:
        counter.update(set(words_of(s)))
    return counter.most_common(n)


def has_emoji(s: str) -> bool:
    return bool(_EMOJI_RE.search(s))
