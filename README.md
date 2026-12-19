# Gitstalgia

[![PyPI](https://img.shields.io/pypi/v/gitstalgia)](https://pypi.org/project/gitstalgia/) [![CI](https://github.com/vrdn-23/gitstalgia/actions/workflows/ci.yml/badge.svg)](https://github.com/vrdn-23/gitstalgia/actions/workflows/ci.yml)

*Your repo's year, relived.*

Point Gitstalgia at any local git repository and get back **one self-contained HTML file** that plays like a year-end "wrapped": full-screen story slides, one big number per slide, bold colour, a little humour, and a shareable card at the end. Everyone on the team can open the same file, type their name, and get **their own chapter**: how their year looked in that repo.

<p align="center">
  <img src="https://raw.githubusercontent.com/vrdn-23/gitstalgia/main/docs/screenshots/broadsheet-cover.png" width="160" alt="the Broadsheet masthead">
  <img src="https://raw.githubusercontent.com/vrdn-23/gitstalgia/main/docs/screenshots/wrapped-headline.png" width="160" alt="the headline in the default theme">
  <img src="https://raw.githubusercontent.com/vrdn-23/gitstalgia/main/docs/screenshots/terminal-clocks.png" width="160" alt="the Terminal's hour histogram">
  <img src="https://raw.githubusercontent.com/vrdn-23/gitstalgia/main/docs/screenshots/retro-os-rhythm.png" width="160" alt="Retro OS windows cascading">
  <img src="https://raw.githubusercontent.com/vrdn-23/gitstalgia/main/docs/screenshots/mission-control-shoutouts.png" width="160" alt="Mission Control's GO/NO-GO poll">
  <img src="https://raw.githubusercontent.com/vrdn-23/gitstalgia/main/docs/screenshots/casefile-picker.png" width="160" alt="the Case File name picker">
  <img src="https://raw.githubusercontent.com/vrdn-23/gitstalgia/main/docs/screenshots/arcade-glance.png" width="160" alt="pixel digits and heatmap in Arcade">
  <img src="https://raw.githubusercontent.com/vrdn-23/gitstalgia/main/docs/screenshots/tarot-archetype.png" width="160" alt="a Tarot archetype">
  <img src="https://raw.githubusercontent.com/vrdn-23/gitstalgia/main/docs/screenshots/one-piece-share.png" width="160" alt="the One Piece wanted poster">
</p>

Left to right: the Broadsheet masthead, the headline in the default theme, the Terminal's hour histogram, Retro OS windows cascading, Mission Control's GO/NO-GO poll, the Case File name picker, pixel digits and heatmap in Arcade, a Tarot archetype, the One Piece wanted poster. Every theme gets every slide; each picture here is a different slide in a different theme.

Everything comes from `git log`. No GitHub API, no network, no accounts, no AI. The output never contains source code: only counts, dates, author names, commit subjects (optional) and directory names (optional).

Example pages, generated from public repos and attached to [every release](https://github.com/vrdn-23/gitstalgia/releases/latest): [vLLM](https://github.com/vrdn-23/gitstalgia/releases/latest/download/vllm-2026.html) · [PyTorch](https://github.com/vrdn-23/gitstalgia/releases/latest/download/pytorch-2026.html) · [text-embeddings-inference](https://github.com/vrdn-23/gitstalgia/releases/latest/download/text-embeddings-inference-2026.html), plus text-embeddings-inference in every theme: [One Piece](https://github.com/vrdn-23/gitstalgia/releases/latest/download/text-embeddings-inference-2026-one-piece.html) · [Terminal](https://github.com/vrdn-23/gitstalgia/releases/latest/download/text-embeddings-inference-2026-terminal.html) · [Broadsheet](https://github.com/vrdn-23/gitstalgia/releases/latest/download/text-embeddings-inference-2026-broadsheet.html) · [Arcade](https://github.com/vrdn-23/gitstalgia/releases/latest/download/text-embeddings-inference-2026-arcade.html) · [Mission Control](https://github.com/vrdn-23/gitstalgia/releases/latest/download/text-embeddings-inference-2026-mission-control.html) · [Case File](https://github.com/vrdn-23/gitstalgia/releases/latest/download/text-embeddings-inference-2026-casefile.html) · [Tarot](https://github.com/vrdn-23/gitstalgia/releases/latest/download/text-embeddings-inference-2026-tarot.html) · [Retro OS](https://github.com/vrdn-23/gitstalgia/releases/latest/download/text-embeddings-inference-2026-retro-os.html). Each link downloads the file; open it locally. `scripts/examples.sh <dir>` builds the same set.

## Run it

You need `git` (2.24 or newer) and [uv](https://docs.astral.sh/uv/) (or any Python 3.11+). Nothing else is installed at runtime; the package has zero dependencies.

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

Pick a look with `--theme` (or `theme = "…"` in `gitstalgia.toml`); see [Themes](#themes).

In the page: tap or click to advance (left third goes back), swipe on a phone, `←` `→` or space on a keyboard. "Find my chapter" opens a name picker: type a name or email, pick yourself, and your chapter plays, ending in a share card you can copy as text or download as a 1080×1350 PNG. Deep links work: `my-repo-2026.html#me=Jane%20Doe` opens straight into Jane's chapter; `#repo` skips the cover.

Useful flags:

```
gitstalgia PATH [--year 2025 | --since 2026-04-01 --until 2026-09-30] [--theme one-piece]
                [--name "Display name"] [--out file.html] [--branch main]
                [--config gitstalgia.toml] [--json model.json] [--no-compress] [--quiet]
gitstalgia --list-themes                                              # every look that ships
gitstalgia --from-json model.json --theme tarot --out file.html       # re-skin a saved model without touching git
```

`--year` reviews a calendar year (default: the current one). `--since`/`--until` review any range of up to 366 days, inclusive, in each author's local time: a fiscal year, a quarter, "the last 12 months". `--since` alone runs to today; `--until` alone means the year ending on that day. The story adapts: month charts show only the months in range, the heatmap spans the range, and copy says "1 Apr – 30 Sep 2026" instead of "2026".

Exit code 1 means not a git repository (or git failed), 2 means no commits in the period, 3 means a bad flag, config file, theme or JSON model. `out` in a config file must be a relative path (the file may come from the repository being analysed); `--out` may point anywhere. Unknown keys in the config file are errors, so a typo cannot silently disable a privacy setting.

## How it runs, and why your code stays put

Gitstalgia is deterministic and entirely local. The same repository state always produces the same file (only the "generated on" date changes).

**What it reads.** Five git commands, run as subprocesses: `git log --numstat` for the period's commits, `git log --merges` for the merge count, `git log` once more for each author's first-ever commit date, `git for-each-ref` for tags, and `git rev-parse` to detect a shallow clone. `--numstat` returns per-file *line counts* (`12 3 src/app.py`), never the lines themselves. File contents and diffs are never read, so your source code is never loaded into memory, let alone written anywhere.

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
| source code, diffs, file contents | never | — |

The name picker can still match a typed email: the page stores a 32-bit FNV-1a hash of each address, computed in Python and matched in JavaScript. A hash that short confirms a guess but cannot be reversed.

**Opening the file.** It works from `file://` with no server. Copy text, copy link and download image use the clipboard and a local canvas. Picking a name writes only the URL hash. If you can read the HTML, you have seen everything it knows.

One caveat: this is the same information as your `git log`. For a private repository, share the HTML the way you would share that log.

## Themes

A theme changes three things at once: the **skin** (palette, type, textures), the **voice** (every line of copy, including the names and blurbs of all eleven archetypes and six time personas) and the **stage** (how the slides are presented). The statistics never change, and every theme passes the same browser test: buttons, name picker, both decks, share card, keyboard, deep links.

| `--theme` | Stage | The year as… | Archetypes become… |
|---|---|---|---|
| `wrapped` (default) | story cards | a year-end wrapped | The Engine, The Firefighter, The Gardener… |
| `one-piece` | story cards, sea-route progress | a Grand Line log on parchment with line-art straw hat, ship, Log Pose, Devil Fruit and Poneglyphs; nakama, Haki, the Emperors; a WANTED poster with a bounty in ฿ | crew roles: The Captain, The Shipwright, The Navigator, The Sniper… |
| `terminal` | typed prompts | a phosphor-green shell session with ASCII charts | Unix programs: `init (PID 1)`, `cron`, `make`, `diff`… and cron-expression personas |
| `broadsheet` | scrolling pages | a newspaper: masthead, columns, drop caps | the newsroom: Editor-in-Chief, Corrections Desk, Fact-Checker… |
| `arcade` | story cards | a CRT cabinet with pixel-drawn numbers and a hi-score table | character classes: Final Boss, Healer, Combo King, Multiclass… |
| `mission-control` | story cards | a launch: ticking countdown on the cover, live mission clock, GO/NO-GO poll board, a circular mission patch to share | flight roles: Flight Director, EECOM, CAPCOM, Payload Specialist… |
| `casefile` | scrolling pages | a detective's dossier: typewriter, red stamps, polaroids, a redacted reveal | The Mastermind, The Cleaner, The Archivist, The Detective… |
| `tarot` | story cards, 3D flip | a reading: indigo and gold, framed cards | the Major Arcana: The Sun, Strength, The Fool, Justice… |
| `retro-os` | cascading windows | a 90s desktop: dialog windows, a taskbar, a Log On screen, one blue screen | The Kernel, Patch Tuesday, The Help File, The Checksum… |

The share image follows the theme too: a wanted poster, a terminal screen, a tarot card, a mission patch, a dialog box, a hi-score table. The pictures at the top of this page show one slide from each.

Themes are directories under `gitstalgia/themes/`: a `theme.toml` (metadata and vocabulary), a `theme.css` (skin) and an optional `theme.js` (hooks for charts, decorations and the share painter). The default theme's `theme.toml` holds the default copy; other themes override the lines they re-voice, templated (`{commits}`, `{fixes|fire|fires}`) from numbers the model already carries. Adding a theme is writing copy and CSS, not statistics code; a test checks every theme's placeholders against the contract in `gitstalgia/themes/__init__.py`. [docs/THEMES.md](docs/THEMES.md) documents the files, the vocabulary placeholders, the JavaScript hooks and the page context they receive.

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
theme = "wrapped"                # see --list-themes
name = "vLLM"                    # default: directory name
branch = "HEAD"
out = "vllm-2026.html"
tag_pattern = '^v?\d+(\.\d+)+'   # which tags count as releases

[privacy]
show_emails = false              # emails are never embedded unless true
show_messages = true             # commit subjects on a few slides
paths = "dirs"                   # none | dirs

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
uv sync                              # creates .venv from uv.lock, dev tools included
uv run pytest                        # the git tests build real repositories in temp dirs
uv run ruff check gitstalgia tests
uv run mypy gitstalgia
git config core.hooksPath .githooks  # once per clone: lint, type-check and test before every commit
```

CI runs the same three checks on Ubuntu with Python 3.13, then renders this repository in every theme and runs the browser smoke test on each page.

Releases are cut by [release-please](https://github.com/googleapis/release-please): write [conventional commits](https://www.conventionalcommits.org/) (`feat:` bumps the minor version, `fix:` the patch, `feat!:` a breaking change), and a "chore(main): release X.Y.Z" pull request stays open on `main` with the changelog and the version bump in `pyproject.toml` (and `uv.lock`). Merging it tags `vX.Y.Z` and creates the GitHub release; the release workflow then builds that tag, renders the example pages and publishes to PyPI through trusted publishing. The release workflow only runs after CI has passed on `main`, browser smoke test included. Nothing is bumped by hand.

Two Playwright scripts (`npm install --prefix scripts && npx --prefix scripts playwright install chromium`) cover the browser side: `scripts/screenshot.mjs` captures every slide for visual review, and `scripts/smoke.mjs` drives generated pages with real clicks and typing (buttons, picker, engine-specific navigation, both decks, share card and PNG, keyboard, malformed hashes), reading button labels from each page's own vocabulary so every theme is held to the same contract.

Contributions welcome. Good first ideas: a new theme (copy a directory under `gitstalgia/themes/`), more archetypes, multi-repo roll-ups, fetching commit history without blobs so "New faces" works on shallow clones.

## License

MIT
