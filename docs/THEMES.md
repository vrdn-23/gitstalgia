# Writing a theme

A theme changes three things about the generated page and nothing about the statistics:

- **skin**: `theme.css`, loaded after the base stylesheet
- **voice**: `[vocab]` in `theme.toml`, overriding the default copy
- **stage**: the layout engine named in `theme.toml`, plus optional JavaScript hooks in `theme.js`

Every theme passes the same browser test (`scripts/smoke.mjs`), so the page must keep working
when all of these change at once.

## Layout

```
gitstalgia/themes/<slug>/
  theme.toml    metadata, palettes, vocabulary (required)
  theme.css     the skin (wrapped's is empty: the base stylesheet is its skin)
  theme.js      hooks (optional)
```

The directory name is the `--theme` value. Only exact, lowercase names are accepted.

## theme.toml

```toml
[theme]
title = "Arcade"                 # shown by --list-themes
tagline = "Insert coin: …"       # one line, shown by --list-themes
engine = "stories"               # stories | scroll | terminal | windows
progress = "segments"            # segments | route | dots | none
palettes = ["cabinet", "level"]  # cycled slide by slide; each must exist as [data-theme="…"] in theme.css

[theme.fixed]                    # pin a palette to a slide instead of cycling
cover = "cabinet"                # keys: cover, picker, outro, hello, archetype, share

[vocab]
"cover.play" = "Press start"

[archetypes.engine]              # one table per archetype id; [personas.<id>] likewise
title = "The Final Boss"
blurb = "{commits} commits. {share}% of the whole game."
```

### Vocabulary

The default voice lives in `gitstalgia/themes/wrapped/theme.toml`; it defines every key. A theme
overrides the keys it wants and inherits the rest. `VOCAB_VARS` in `gitstalgia/themes/__init__.py`
is the contract: for each key, the placeholders its text may use. A test checks every theme
against it, and `load_theme` rejects keys that are not in the contract.

Placeholders:

| Form | Meaning |
|---|---|
| `{commits}` | a value; numbers are formatted, text is HTML-escaped |
| `{!subject}` | raw HTML built by the page; only the names in `HTML_VARS` are allowed |
| `{n\|commit\|commits}` | pluralise on a numeric var |
| `{name}`, `{period}`, `{year}`, `{yearword}`, `{this}` | available to every key |

Archetype and persona blurbs may use `ARCHETYPE_VARS` (`commits`, `share`, `fixes`, `active_days`,
`median`, `streak`, `langs`, `docs_tests`, `reviews`, `months`) and `PERSONA_VARS` (`pct`), filled
from the model. A theme that renames archetypes must define all eleven, and all six personas.

## theme.css

Palettes are CSS custom property sets on `[data-theme="<palette>"]`: `--bg`, `--bg2`, `--fg`,
`--accent`, `--accent-text`, `--muted`, `--faint`, `--hair`, `--glow1`, `--glow2`, `--disc-alpha`.
The default share-card painter reads `--share-bg1`, `--share-bg2`, `--share-fg`, `--share-accent`,
`--share-font` and `--share-glow`. `html[data-skin="<slug>"]` and `html[data-engine="<engine>"]`
are set on the root for theme- and engine-specific rules.

## theme.js

A theme script assigns an object of hooks to `window.gitstalgiaTheme`. Each hook receives its
arguments, then the page context `ctx`, then the default implementation `fallback`. Return
`fallback(...)` to keep the default; throw and the page logs the error and uses the default.

| Hook | Signature | Replaces |
|---|---|---|
| `heroNum` | `(n, unit, opts, ctx, fallback) → HTMLElement` | the counting hero number; set `node._count = () => …` for an entrance animation |
| `bars` | `(values, labels, hi, opts, ctx, fallback) → HTMLElement` | month and hour bar charts |
| `heatmap` | `(byDay, peakDate, ctx, fallback) → HTMLElement` | the year heatmap |
| `decorate` | `(node, slide, i, ctx, fallback) → void` | nothing; called after each slide is built (`slide.id`, `slide.theme`) |
| `shareCard` | `(person, ctx, fallback) → HTMLElement` | the on-page share card (`id="sharecard"`) |
| `shareCanvas` | `(person, ctx, fallback) → HTMLCanvasElement` | the 1080×1350 PNG painter |

Layout engines are not hooks: they are the files under `gitstalgia/template/engines/` (the file name
is the engine name) and a theme picks one in `theme.toml`. Only the chosen engine is inlined into the page.

### The context

`ctx` is one object shared by every hook (also exposed as `window.gitstalgia.ctx`):

| Group | Members |
|---|---|
| model | `META`, `REPO`, `PEOPLE`, `RANGE`, `FULL`, `PERIOD`, `YEAR`, `NAME`, `THEME`, `REDUCED` (prefers-reduced-motion) |
| voice | `V(key, vars)` HTML, `Vt(key, vars)` text, `tpl(str, vars)`, `archetypeOf(p)`, `personaOf(p)` → `{id, title, blurb}` |
| format | `fmt`, `compact`, `pct`, `esc`, `strip` (HTML → text), `plural`, `firstName`, `initials`, `lenClass`, `parseDate`, `shortDate`, `longDate`, `hour12`, `MONTHS`, `MONTHS_S`, `DAYS`, `MONTH_IDX` |
| DOM | `el(tag, attrs, ...kids)`, `svg(tag, attrs, ...kids)`, `heroText`, `heroNum`, `bars`, `monthBars`, `hourBars`, `heatmap`, `stackedShares`, `board`, `cloud`, `tiles`, `ref`, `dayGrid(byDay)` → `{startCol, max, cells:[{key, v, first, month}]}` |
| share | `shareStats(p)` → `[[value, label], …]`, `shareText(p)`, `baseShareCard(p)`, `baseShareCanvas(p)`, `newCanvas()` → `{c, x, W, H}`, `noise(x, W, H, count, seed, fill)`, `wrapText`, `fitText`, `cssVar(name, fallback)` |

## Checking a theme

```bash
uv run pytest tests/test_themes.py                       # contract: keys, placeholders, palettes, tag safety
uv run gitstalgia . --theme <slug> --out /tmp/t.html     # render
npm install --prefix scripts && node scripts/smoke.mjs /tmp/t.html   # drive it in a browser
node scripts/screenshot.mjs /tmp/t.html /tmp/shots "<a name>"       # one PNG per slide
```
