# Gitstalgia

*Your repo's year, relived.*

Point Gitstalgia at any local git repository and get back **one self-contained HTML file** that plays like a year-end "wrapped": full-screen story slides, one big number per slide, bold colour, a little humour, and a shareable card at the end. Everyone on the team can open the same file, type their name, and get **their own chapter**: how their year looked in that repo.

```
gitstalgia ~/src/vllm --name vLLM
# → vllm-2026.html
```

Everything comes from `git log`. No GitHub API, no network, no accounts. The output never contains source code: only counts, dates, author names, commit subjects (optional) and directory names (optional).

## What's in the story

**The repo's year** (up to 14 slides, empty ones are skipped)

| Slide | What it shows |
|---|---|
| Together | commits, people, time zones, pull requests, files touched |
| The rhythm | commits per month, busiest and quietest month |
| The big day | the single busiest day and what landed |
| The streak | longest run of consecutive days with a commit |
| Around the clock | commits by hour, night share, weekend share, time-zone spread |
| The vocabulary | the most used words in commit subjects, fix/feature/revert mix |
| The languages | share of changed lines by file type |
| The hotspots | the directories that saw the most change |
| The co-pilots | commits that list an AI assistant as co-author (Claude, Copilot, Codex, …) |
| The robots | share of commits from bots |
| New faces | first-time contributors (needs a full clone) |
| Shoutouts | top committers, top reviewers (from `Reviewed-by` / `Approved-by` trailers), duo of the year |
| Shipped | release tags created in the year |

**Your chapter** (up to 12 slides) — commits and rank, lines and biggest commit, a year heatmap, your rhythm (Night Owl, Early Bird, Weekend Warrior, …), longest streak, languages, vocabulary, your co-authors and reviews, first and last commit, your **archetype** (The Firefighter, The Architect, The Gardener, The Marathoner, The Polyglot, The Librarian, The Reviewer, The Engine, The Newcomer, The Cameo, The Steady Hand), and a share card you can copy as text or download as a 1080×1350 PNG.

Navigation: tap left/right, swipe, `←` `→` / space. Deep links work: `file.html#me=Jane%20Doe` opens straight into Jane's chapter, `#repo` skips the cover.

## Install

Python 3.11+ and `git` are the only requirements. No third-party packages at runtime.

```bash
pipx install git+https://github.com/<you>/gitstalgia      # or:
pip install .                                               # from a checkout
python -m gitstalgia --help                                 # or run without installing
```

## Usage

```bash
gitstalgia PATH [--year 2026] [--name "Display name"] [--out file.html]
                [--config gitstalgia.toml] [--branch main] [--json model.json] [--quiet]
gitstalgia --from-json model.json --out file.html   # re-render without touching git
```

Progress goes to stderr; exit code 1 means not a git repo, 2 means no commits in that year.

Runtime: ~15 s for vLLM (15k commits in 2026), ~40 s for PyTorch (19k commits). Output: 100 KB–5 MB depending on contributor count.

## Configuration

Put a `gitstalgia.toml` in the repo (picked up automatically) or pass `--config`. Everything is optional; flags override the file.

```toml
[gitstalgia]
year = 2026
name = "vLLM"               # default: directory name
branch = "HEAD"
out = "vllm-2026.html"
tag_pattern = '^v?\d+(\.\d+)+'   # which tags count as releases

[privacy]
show_emails = false         # emails are never embedded unless true
show_messages = true        # commit subjects on a few slides (first/last/biggest commit, words)
paths = "dirs"              # none | dirs | files — what of file paths may appear

[authors]
bots = ['\[bot\]', '\bbot\b', 'mergebot', 'dependabot', 'renovate', 'github-actions']   # regex, name or email
exclude = []                # remove people entirely
ai = ['\bclaude\b', '\bcopilot\b', '\bcodex\b', '-agent\b']   # co-authors counted as AI assistants

[authors.aliases]           # merge identities: display name → emails, other names, GitHub handles
"Jane Doe" = ["jane@old-employer.com", "jdoe", "github:janedoe"]
```

Identities are also merged automatically: `.mailmap` is honoured, identical display names are folded together (an alias with a distinct display name splits them again), and `12345+handle@users.noreply.github.com` emails give the GitHub handle so `Approved by: https://github.com/handle` trailers credit the right person. Commits *authored* by an AI assistant count as bot commits; assistants listed as co-authors feed "The co-pilots" slide.

## Privacy

- The HTML embeds a JSON model of statistics, never file contents or diffs.
- Emails are not embedded by default: every string in the model is scrubbed of email addresses (a name that is only an email keeps its local part). The name picker matches a typed email against an FNV-1a hash.
- `show_messages = false` removes every commit subject; `paths = "none"` removes directory names.
- The file is static. Opening it, picking a name or downloading the card sends nothing anywhere.

## Development

```bash
python -m venv .venv && .venv/bin/pip install -e '.[dev]'
.venv/bin/pytest
```

Two Playwright scripts (`npm i playwright && npx playwright install chromium`, run them from a folder where `playwright` resolves) cover the browser side: `scripts/screenshot.mjs` captures every slide for visual review, and `scripts/smoke.mjs` drives a generated page by real clicks and typing (buttons, picker, taps, rapid taps, share card, keyboard, malformed hashes) with animations on.

Design notes live in `docs/superpowers/specs/`, the implementation plan in `docs/superpowers/plans/`.
