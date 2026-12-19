# Gitstalgia

[![PyPI](https://img.shields.io/pypi/v/gitstalgia)](https://pypi.org/project/gitstalgia/) [![CI](https://github.com/vrdn-23/gitstalgia/actions/workflows/ci.yml/badge.svg)](https://github.com/vrdn-23/gitstalgia/actions/workflows/ci.yml)

*Your repo's year, relived.*

Point Gitstalgia at any local git repository and get back **one self-contained HTML file** that plays like a year-end "wrapped": full-screen story slides, one big number per slide, bold colour, a little humour, and a shareable card at the end. Everyone on the team can open the same file, type their name, and get **their own chapter**: how their year looked in that repo.

<p align="center">
  <img src="docs/screenshots/repo-00-cover.png" width="180" alt="Cover slide">
  <img src="docs/screenshots/repo-05-clocks.png" width="180" alt="Around the clock slide">
  <img src="docs/screenshots/repo-09-ai.png" width="180" alt="AI co-pilots slide">
  <img src="docs/screenshots/me-04-rhythm.png" width="180" alt="Personal rhythm slide">
  <img src="docs/screenshots/me-11-share.png" width="180" alt="Share card">
</p>

Everything comes from `git log`. No GitHub API, no network, no accounts, no AI. The output never contains source code: only counts, dates, author names, commit subjects (optional) and directory names (optional).

Live examples, generated from public repos: [vLLM](examples/vllm-2026.html) · [PyTorch](examples/pytorch-2026.html) · [text-embeddings-inference](examples/text-embeddings-inference-2026.html) (download and open locally; GitHub does not render HTML).

## Run it

You need `git` and [uv](https://docs.astral.sh/uv/) (or any Python 3.11+). Nothing else is installed at runtime; the package has zero dependencies.

**One-off, nothing installed** (uv fetches the [PyPI package](https://pypi.org/project/gitstalgia/) into a cache and runs it):

```bash
uvx gitstalgia ~/src/my-repo --name "My Repo"
#   Reading commits for 2026 from /Users/you/src/my-repo (HEAD)…
#     1,204 commits in 0.8s
#     38 people, 2 bots
#   Wrote my-repo-2026.html (412 KB)
open my-repo-2026.html          # or double-click it; then send the file to the team
```

**As a tool on your PATH:**

```bash
uv tool install gitstalgia       # or: pip install gitstalgia
gitstalgia ~/src/my-repo --name "My Repo"
```

**From a checkout** (pinned by `uv.lock`; also the way to run unreleased changes):

```bash
git clone https://github.com/vrdn-23/gitstalgia.git && cd gitstalgia
uv run gitstalgia ~/src/my-repo --name "My Repo"
```

Straight from GitHub without cloning: `uvx --from git+https://github.com/vrdn-23/gitstalgia gitstalgia ~/src/my-repo`.

In the page: tap or click to advance (left third goes back), swipe on a phone, `←` `→` or space on a keyboard. "Find my chapter" opens a name picker: type a name or email, pick yourself, and your chapter plays, ending in a share card you can copy as text or download as a 1080×1350 PNG. Deep links work: `my-repo-2026.html#me=Jane%20Doe` opens straight into Jane's chapter; `#repo` skips the cover.

Useful flags:

```
gitstalgia PATH [--year 2025 | --since 2026-04-01 --until 2026-09-30]
                [--name "Display name"] [--out file.html] [--branch main]
                [--config gitstalgia.toml] [--json model.json] [--no-compress] [--quiet]
gitstalgia --from-json model.json --out file.html     # re-render a saved model without touching git
```

`--year` reviews a calendar year (default: the current one). `--since`/`--until` review any range of up to 366 days, inclusive, in each author's local time: a fiscal year, a quarter, "the last 12 months". `--since` alone runs to today; `--until` alone means the year ending on that day. The story adapts: month charts show only the months in range, the heatmap spans the range, and copy says "1 Apr – 30 Sep 2026" instead of "2026".

Exit code 1 means not a git repository (or git failed), 2 means no commits in that year.

## How it runs, and why your code stays put

Gitstalgia is deterministic and entirely local. The same repository state always produces the same file (only the "generated on" date changes).

**What it reads.** Four git commands, run as subprocesses: `git log --numstat` for the year's commits, `git log` once more for each author's first-ever commit date, `git for-each-ref` for tags, and `git rev-parse` to detect a shallow clone. `--numstat` returns per-file *line counts* (`12 3 src/app.py`), never the lines themselves. File contents and diffs are never read, so your source code is never loaded into memory, let alone written anywhere.

**What it does not do.** There is no network code in the package: no HTTP client, no API calls, no language model, no telemetry, no fonts or scripts fetched from a CDN. You can verify this yourself: `grep -rn "urllib\|http\|socket" gitstalgia/` returns nothing. The test suite asserts the output contains no `<script src`, no external stylesheets and no `fetch(`.

**What ends up in the HTML.** A compressed JSON model of statistics, plus inline CSS and JavaScript. Concretely, and all of it optional through the config below:

| Data | In the file by default? | Switch |
|---|---|---|
| counts, dates, hours, streaks, percentages | yes | — |
| contributor display names (as in `git log`) | yes | `[authors] exclude`, `[authors.aliases]` |
| commit subject lines (first/last/biggest commit, word cloud) | yes | `show_messages = false` |
| top-level directory names | yes | `paths = "none"` |
| release tag names | yes | `tag_pattern` |
| email addresses | **no** — every string is scrubbed; a name that is only an email keeps its local part | `show_emails = true` |
| file paths | no | `paths = "files"` |
| source code, diffs, file contents | never | — |

The name picker can still match a typed email: the page stores a 32-bit FNV-1a hash of each address, computed in Python and matched in JavaScript. A hash that short confirms a guess but cannot be reversed.

**Opening the file.** It works from `file://` with no server. Copy text, copy link and download image use the clipboard and a local canvas. Picking a name writes only the URL hash. If you can read the HTML, you have seen everything it knows.

One caveat: this is the same information as your `git log`. For a private repository, share the HTML the way you would share that log.

## What's in the story

**The repo's year** (slides whose stat is empty are skipped)

| Slide | What it shows |
|---|---|
| Together | commits, people, time zones, pull requests, files touched |
| The rhythm | commits per month, busiest and quietest month |
| The big day | the single busiest day and what landed |
| The streak | longest run of consecutive days with a commit |
| Around the clock | commits by hour (each author's local time), night share, weekend share, time-zone spread |
| The vocabulary | the most used words in commit subjects, fix/feature/revert mix |
| The languages | share of changed lines by file type |
| The hotspots | the directories that saw the most change |
| The co-pilots | commits that list an AI assistant as co-author (Claude, Copilot, Codex, Cursor, …) |
| The robots | share of commits from bots |
| New faces | first-time contributors (needs a full, non-shallow clone) |
| Shoutouts | top committers, top reviewers (from `Reviewed-by` / `Approved by` trailers), duo of the year |
| Shipped | release tags created in the year |

**Your chapter**: commits and rank, lines and biggest commit, a year heatmap, your rhythm (Night Owl, Early Bird, Weekend Warrior, Lunch Breaker, Nine-to-Fiver, All Hours), longest streak, languages, vocabulary, your co-authors and reviews, first and last commit, your **archetype** (The Engine, The Firefighter, The Gardener, The Architect, The Marathoner, The Polyglot, The Librarian, The Reviewer, The Newcomer, The Cameo, The Steady Hand), and a share card.

Reviewer data comes from trailers that merge tooling writes into commit messages (`Approved by: https://github.com/handle` on PyTorch, `Reviewed-by:` in Gerrit/kernel-style projects). Repos whose reviews live only in the GitHub UI simply don't get that slide.

## Configuration

Put a `gitstalgia.toml` in the repo (picked up automatically) or pass `--config`. Everything is optional; flags override the file.

```toml
[gitstalgia]
year = 2026                      # or a range: since = 2026-04-01, until = 2026-09-30
name = "vLLM"                    # default: directory name
branch = "HEAD"
out = "vllm-2026.html"
tag_pattern = '^v?\d+(\.\d+)+'   # which tags count as releases

[privacy]
show_emails = false              # emails are never embedded unless true
show_messages = true             # commit subjects on a few slides
paths = "dirs"                   # none | dirs | files

[authors]
bots = ['\[bot\]', '\bbot\b', 'mergebot', 'dependabot', 'renovate', 'github-actions']   # regex on name or email
exclude = []                     # remove people entirely
ai = ['^claude(\s+(opus|sonnet|haiku|code|\d).*)?$', '^(github\s+)?copilot$', '-agent$']  # assistants

[authors.aliases]                # merge identities: display name → emails, other names, GitHub handles
"Jane Doe" = ["jane@old-employer.com", "jdoe", "github:janedoe"]
```

Identities are also merged automatically: `.mailmap` is honoured, identical display names are folded together (an alias with a distinct display name splits them again), and `12345+handle@users.noreply.github.com` emails give the GitHub handle so `Approved by` trailers credit the right person. Commits *authored* by an AI assistant count as bot commits; assistants listed as co-authors feed "The co-pilots" slide.

## Performance

| Repo | Commits in 2026 | Contributors | Time | Output |
|---|---|---|---|---|
| text-embeddings-inference | 102 | 53 | 0.2 s | 60 KB |
| vLLM | 15,443 | 2,642 | ~15 s | ~0.6 MB |
| PyTorch | 16,633 (+2,014 bot) | 1,641 | ~40 s | ~0.5 MB |

Most of the time is `git log --numstat` itself. The model is gzip-compressed inside the page and inflated by the browser (`--no-compress` writes plain JSON, about 8× larger, if you want to grep the file or support a pre-2023 browser).

## Development

```bash
uv sync --extra dev          # creates .venv from uv.lock
uv run pytest                # 75+ tests; each builds a real git repo in a temp dir
uv run ruff check gitstalgia tests
```

CI runs the same two commands on Ubuntu with Python 3.13, plus the browser smoke test below. Releasing: bump `__version__` in `gitstalgia/__init__.py`, commit, then `git tag vX.Y.Z && git push origin vX.Y.Z`; the release workflow tests, builds, publishes to PyPI via trusted publishing and creates the GitHub release.

Two Playwright scripts (`npm i playwright && npx playwright install chromium`, run from a folder where `playwright` resolves) cover the browser side: `scripts/screenshot.mjs` captures every slide for visual review, and `scripts/smoke.mjs` drives a generated page with real clicks and typing (buttons, picker, taps, rapid taps, share card, keyboard, malformed hashes).

Contributions welcome. Good first ideas: more archetypes, multi-repo roll-ups, fetching commit history without blobs so "New faces" works on shallow clones.

## License

MIT
