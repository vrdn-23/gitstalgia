/* Gitstalgia story player — vanilla JS, no dependencies.
   Reads the embedded JSON model and builds two decks:
     repo  : cover → repo slides → picker → outro
     me    : personal slides → share card
   Themes (see gitstalgia/themes/) change three things here:
     voice  : every string goes through V(key, vars); a theme overrides keys in #gitstalgia-theme
     stage  : one of four layout engines (stories, scroll, terminal, windows) presents the same slides
     hooks  : window.gitstalgiaTheme may replace the hero number, charts, share card and PNG painter
   Navigation: tap zones (stories), ← → Space, swipe. Deep links: #repo&s=N, #me=<name>&s=N, #pick */
(async () => {
  "use strict";
  async function loadModel() {
    const node = document.getElementById("gitstalgia-data");
    let text = node.textContent;
    if (node.dataset.encoding === "gzip+base64") {
      if (typeof DecompressionStream === "undefined") {
        document.body.innerHTML = '<p style="font:600 18px/1.4 system-ui;color:#f6f3ff;padding:32px;max-width:40ch">This page needs a browser from 2023 or later (Chrome 80+, Safari 16.4+, Firefox 113+). Or regenerate it with <code>--no-compress</code>.</p>';
        throw new Error("DecompressionStream unavailable");
      }
      const bytes = Uint8Array.from(atob(text.trim()), ch => ch.charCodeAt(0));
      text = await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"))).text();
    }
    return JSON.parse(text);
  }
  const DATA = await loadModel();
  const THEME = (() => { try { return JSON.parse(document.getElementById("gitstalgia-theme").textContent); } catch { return {}; } })();
  const HOOKS = window.gitstalgiaTheme || {};
  const VOCAB = THEME.vocab || {};
  const META = DATA.meta, REPO = DATA.repo, PEOPLE = DATA.people || [];
  const YEAR = META.year, NAME = META.name;
  const RANGE = META.range || { start: `${YEAR}-01-01`, end: `${YEAR}-12-31` };
  const FULL = META.full_year !== false;                 // a whole calendar year
  const PERIOD = META.period || String(YEAR);            // "2026" or "1 Apr – 30 Sep 2026"
  const THIS = FULL ? "this year" : "in this period";
  const YEARWORD = FULL ? "year" : "stretch";
  const REDUCED = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const PALETTES = THEME.palettes && THEME.palettes.length ? THEME.palettes : ["plum", "coral", "lime", "cobalt", "tangerine", "mint"];
  const FIXED = Object.assign({ cover: "noir", picker: "ink", outro: "noir", hello: "plum", archetype: "noir", share: "ink" }, THEME.fixed || {});
  const MONTHS = ["January","February","March","April","May","June","July","August","September","October","November","December"];
  const MONTHS_S = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];
  const DAYS = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"];

  /* ---------- formatting ---------- */
  const nf = new Intl.NumberFormat("en-US");
  const fmt = n => nf.format(Math.round(n || 0));
  const compact = n => Math.abs(n) >= 1e6 ? (n / 1e6).toFixed(n >= 1e7 ? 0 : 1).replace(/\.0$/, "") + "M"
                      : Math.abs(n) >= 1e4 ? Math.round(n / 1e3) + "k" : fmt(n);
  const pct = x => { const v = (x || 0) * 100; return (v > 0 && v < 10 ? v.toFixed(1).replace(/\.0$/, "") : Math.round(v)) + "%"; };
  const parseDate = s => { const [y, m, d] = s.split("-").map(Number); return new Date(y, m - 1, d); };
  const longDate = s => parseDate(s).toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long" });
  const shortDate = s => parseDate(s).toLocaleDateString("en-GB", { day: "numeric", month: "short" }).replace(/ /g, " ");
  const hour12 = h => h === 0 ? "midnight" : h === 12 ? "noon" : h < 12 ? h + "am" : (h - 12) + "pm";
  const firstName = n => (n || "").trim().split(/\s+/)[0] || n;
  const plural = (n, one, many) => n === 1 ? one : (many || one + "s");
  const lenClass = s => { const L = String(s).length; return L <= 4 ? "" : L <= 5 ? "len-5" : L <= 7 ? "len-7" : L <= 9 ? "len-9" : L <= 14 ? "len-14" : "len-99"; };
  const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  function fnv1a32(str) {
    let h = 0x811c9dc5;
    for (const b of new TextEncoder().encode(str)) { h ^= b; h = Math.imul(h, 0x01000193) >>> 0; }
    return h.toString(16).padStart(8, "0");
  }

  /* ---------- voice: vocabulary + templates ----------
     {var} inserts a value (numbers formatted, strings escaped), {!var} inserts raw HTML,
     {var|one|many} pluralises on a numeric var. Unknown vars become "". */
  const BASE = {
    "cover.eyebrow": "{period} · {yearword} in review",
    "cover.lede": "Your {yearword} in commits.",
    "cover.play": "Play the {yearword} ▸",
    "cover.find": "Find my chapter",
    "cover.foot": "<b>{commits}</b> commits · <b>{authors}</b> {authors|person|people}",
    "headline.eyebrow": "Together",
    "headline.unit": "commits",
    "headline.lede": "from <b>{authors}</b> {authors|person|people}{!tz}.",
    "headline.tz": " across <b>{zones}</b> time zones",
    "headline.prs": "{n} pull requests",
    "headline.merges": "{n} merges",
    "headline.files": "{n} files touched",
    "rhythm.eyebrow": "The rhythm",
    "rhythm.lede": "was the busiest month, with <b>{commits}</b> commits.{!quiet}",
    "rhythm.quiet": " {month} was the quiet one.",
    "bigday.eyebrow": "The big day",
    "bigday.lede": "<b>{commits}</b> commits landed in a single day.",
    "bigday.foot": "Among them: {!subject}",
    "streak.eyebrow": "The streak",
    "streak.unit": "days",
    "streak.lede": "in a row with at least one commit, from <b>{start}</b> to <b>{end}</b>.",
    "streak.lede_long": "Not one day off. Someone committed every single day from <b>{start}</b> to <b>{end}</b>.",
    "streak.newyear": "{n} {n|commit|commits} landed on New Year's Day.",
    "streak.christmas": " {n} on Christmas Day.",
    "clocks.eyebrow": "Around the clock",
    "clocks.none": "No late nights",
    "clocks.lede": "of commits landed between 10pm and 5am, by each author's own clock. Peak hour: <b>{peak}</b>.",
    "clocks.lede_none": "Everything shipped at a civilised hour. Peak hour: <b>{peak}</b>, by each author's own clock.",
    "clocks.weekends": "on weekends",
    "clocks.spread": "time-zone spread",
    "words.eyebrow": "The vocabulary",
    "words.lede": "showed up in <b>{n}</b> commit messages.",
    "words.foot": "By type: {!mix}",
    "words.reverts": " · <b>{n}</b> reverts",
    "languages.eyebrow": "The languages",
    "languages.lede": "<b>{share}</b> of all changed lines.{!second}",
    "languages.second": " Then {lang} at {share}.",
    "languages.foot": "<b>+{added}</b> lines added, <b>−{removed}</b> removed. Net <b>{net}</b>.",
    "hotspots.eyebrow": "The hotspots",
    "hotspots.lede": "saw <b>{share}</b> of the action.",
    "ai.eyebrow": "The co-pilots",
    "ai.lede": "of commits listed an AI assistant as co‑author. That's <b>{commits}</b> commits.",
    "ai.foot": "Some commits credit more than one assistant.",
    "robots.eyebrow": "The robots",
    "robots.unit": "commits",
    "robots.lede": "came from bots. <b>{share}</b> of everything. They never took a weekend.",
    "newcomers.eyebrow": "New faces",
    "newcomers.unit": "{n|person|people}",
    "newcomers.lede": "made their very first commit here {this}.",
    "newcomers.foot": "Including {!names}.",
    "shoutouts.eyebrow": "Shoutouts",
    "shoutouts.hero": "Thank you",
    "shoutouts.commits": "Most commits",
    "shoutouts.reviews": "Most reviews",
    "shoutouts.duo": "Duo of the year",
    "shoutouts.duo_lede": "<b>{a}</b> & <b>{b}</b> co-authored <b>{commits}</b> commits.",
    "shipped.eyebrow": "Shipped",
    "shipped.unit": "{n|release|releases}",
    "shipped.lede": "tagged {this}. First <b>{first}</b> in {month}, latest <b>{last}</b>.",
    "shipped.more": "+{n} more",
    "picker.eyebrow": "Now, your turn",
    "picker.hero": "Who are you?",
    "picker.placeholder": "Type your name or email…",
    "picker.hint": "Most active {this}. Start typing to find yourself.",
    "picker.count": "{!top}{n} contributors",
    "picker.top": "Top {n} of ",
    "picker.no_email": "No match for that email. Try your name as it appears in git.",
    "picker.no_name": "Nobody by that name. Try a shorter part of it, or your email.",
    "picker.browse": "Just browsing →",
    "picker.commits": "{n} {n|commit|commits}",
    "outro.eyebrow": "That's a wrap",
    "outro.lede": "<b>{commits}</b> commits, <b>{authors}</b> {authors|person|people}, {span}. Send this file to the team: everyone can find their own chapter.",
    "outro.find": "Find my chapter",
    "outro.replay": "Replay",
    "outro.foot": "Made with gitstalgia · generated {date}",
    "hello.eyebrow": "{!brand} · {period}",
    "hello.hero": "Hi, {first}.",
    "hello.lede": "This is your {yearword} in {name}, one slide at a time.",
    "hello.lede_cameo": "You dropped by {this}. Let's see what you left behind.",
    "hello.switch": "Not you? {!link}",
    "hello.switch_link": "Pick someone else",
    "number.eyebrow": "Your commits",
    "number.unit": "{n|commit|commits}",
    "number.lede_cameo": "One of <b>{people}</b> people who shipped something here {this}.",
    "number.lede_rank": "That puts you in the <b>top {percentile}%</b> of {people} contributors{!ranknote}.",
    "number.rank": ", <b>#{rank}</b> overall",
    "number.lede_share": "<b>{share}</b> of everything that landed {this}.",
    "number.foot": "{share} of all commits · {prs} pull requests",
    "footprint.eyebrow": "Your footprint",
    "footprint.unit": "lines",
    "footprint.lede": "<b>+{added}</b> added, <b>−{removed}</b> removed, across <b>{files}</b> {files|file|files}.",
    "footprint.biggest": "Biggest commit",
    "footprint.foot": "{lines} lines in one go.",
    "glance.eyebrow": "Your {yearword} at a glance",
    "glance.unit": "{n|day|days}",
    "glance.lede": "with at least one commit. Your busiest: <b>{date}</b>, {commits} {commits|commit|commits}.",
    "myrhythm.eyebrow": "Your rhythm",
    "myrhythm.foot": "Favourite day: <b>{day}</b> · favourite hour: <b>{hour}</b>",
    "mystreak.eyebrow": "Your longest streak",
    "mystreak.unit": "days",
    "mystreak.lede": "in a row, <b>{start}</b> to <b>{end}</b>.{!sleep}",
    "mystreak.sleep": " Did you sleep?",
    "mylanguages.eyebrow": "Your languages",
    "mylanguages.lede": "<b>{share}</b> of your changes.{!others}",
    "mylanguages.others": " {n} other {n|language|languages} too.",
    "mylanguages.foot": "Mostly in <b>{!dirs}</b>.",
    "mywords.eyebrow": "Your vocabulary",
    "mywords.mix": "Your mix",
    "mywords.lede": "is your word. It appeared in <b>{n}</b> of your commit messages.",
    "mywords.lede_mix": "Here's how your commits break down.",
    "mywords.foot": "By type: {!mix}",
    "mywords.free": "no conventional prefixes. Free spirit.",
    "people.eyebrow": "Your people",
    "people.coauthor": "co-authored <b>{commits}</b> {commits|commit|commits} with you{!others}.",
    "people.others": ". {!names} {were} in there too",
    "people.reviews_unit": "reviews",
    "people.reviews": "You signed off on other people's work <b>{n}</b> {n|time|times}. Someone has to read all this.",
    "people.ai_unit": "{n|commit|commits}",
    "people.ai": "of yours listed an AI assistant as co‑author. <b>{share}</b> of your {yearword}.",
    "people.foot_reviews": "You reviewed <b>{n}</b> changes.",
    "people.foot_ai": "<b>{n}</b> of your commits ({share}) had an AI co-pilot.",
    "firsts.eyebrow": "Firsts and lasts",
    "firsts.welcome": "Welcome aboard",
    "firsts.hero": "Bookends",
    "firsts.badge": "New here",
    "firsts.lede": "Your {period} in two commits.",
    "firsts.first": "First commit",
    "firsts.last": "Latest commit",
    "archetype.eyebrow": "Your archetype",
    "archetype.mask": "?",
    "share.eyebrow": "Your card",
    "share.copy": "Copy text",
    "share.link": "Copy link",
    "share.png": "Download image",
    "share.repo": "{name}'s {yearword} ▸",
    "share.other": "Someone else?",
    "share.brand": "made with gitstalgia",
    "share.text": "My {period} in {name}: {commits} {commits|commit|commits}, {lines} lines, {days} active days. {archetype} · {persona}. #gitstalgia",
    "share.k_commits": "{n|commit|commits}",
    "share.k_lines": "lines changed",
    "share.k_days": "active days",
    "share.k_streak": "longest streak",
    "share.k_lang": "top language",
    "share.k_rhythm": "rhythm",
    "menu.repo": "The repo's {yearword}",
    "menu.find": "Find my chapter",
    "menu.switch": "Switch person",
    "menu.replay": "Replay {first}'s chapter",
    "menu.copy": "Copy link to this slide",
    "menu.restart": "Start over",
    "toast.copied": "Copied your summary",
    "toast.link": "Link copied",
    "toast.png": "Image downloaded",
    "toast.notfound": "Couldn't find that person. Pick again.",
    "nav.prev": "Previous",
    "nav.next": "Next",
    "nav.menu": "Menu",
    "nav.slide": "Slide {i} of {n}",
  };
  const COMMON = { name: NAME, period: PERIOD, year: String(YEAR), yearword: YEARWORD, this: THIS };
  function tpl(str, vars) {
    const all = Object.assign({}, COMMON, vars || {});
    return String(str).replace(/\{(!?)([a-z_]+)(?:\|([^|}]*)\|([^}]*))?\}/g, (_, raw, key, one, many) => {
      const v = all[key];
      if (one !== undefined) return Number(v) === 1 ? one : many;
      if (v == null) return "";
      if (typeof v === "number") return fmt(v);
      return raw ? String(v) : esc(v);
    });
  }
  const V = (key, vars) => tpl(VOCAB[key] ?? BASE[key] ?? key, vars);
  const strip = html => new DOMParser().parseFromString(String(html ?? ""), "text/html").body.textContent;  // never executes markup
  const Vt = (key, vars) => strip(V(key, vars));   // text-only (buttons, labels, placeholders)
  /* a theme may rename an archetype or persona and re-template its blurb from the model's vars */
  const voiced = (entry, group) => {
    const o = VOCAB[group] && VOCAB[group][entry.id];
    if (o && entry.vars) return { id: entry.id, title: strip(tpl(o.title, entry.vars)), blurb: tpl(o.blurb, entry.vars) };
    return { id: entry.id, title: entry.title, blurb: esc(entry.blurb) };   // models saved before 0.2 carry no vars: keep their English copy
  };
  const archetypeOf = p => voiced(p.archetype, "archetypes");
  const personaOf = p => voiced(p.time_persona, "personas");

  /* ---------- DOM helpers ---------- */
  function el(tag, attrs, ...kids) {
    const n = document.createElement(tag);
    if (attrs) for (const [k, v] of Object.entries(attrs)) {
      if (v == null || v === false) continue;
      if (k === "class") n.className = v;
      else if (k === "html") n.innerHTML = v;
      else if (k.startsWith("on")) n.addEventListener(k.slice(2), v);
      else n.setAttribute(k, v === true ? "" : v);
    }
    for (const k of kids.flat()) if (k != null && k !== false) n.append(k.nodeType ? k : document.createTextNode(String(k)));
    return n;
  }
  const svgNS = "http://www.w3.org/2000/svg";
  function svg(tag, attrs, ...kids) {
    const n = document.createElementNS(svgNS, tag);
    for (const [k, v] of Object.entries(attrs || {})) n.setAttribute(k, v);
    for (const k of kids.flat()) if (k != null) n.append(k.nodeType ? k : document.createTextNode(String(k)));
    return n;
  }
  const eyebrow = (html) => el("p", { class: "eyebrow", html });
  const brandHtml = () => `<span class="brand-name">${esc(NAME)}</span>`;
  const lede = (html) => el("p", { class: "lede", html });
  const foot = (html, cls) => el("p", { class: "foot " + (cls || ""), html });
  const spacer = () => el("div", { class: "spacer" });
  const q = s => `<q>${esc(s)}</q>`;

  /* hero number with count-up (themes may replace it, e.g. pixel digits) */
  function baseHeroNum(n, unit, opts = {}) {
    const text = opts.compact ? compact(n) : fmt(n);
    const h = el("h1", { class: "hero " + lenClass(text + (unit ? " " : "")) + (opts.accent ? " accent" : "") });
    const num = el("span", { class: "num" }, REDUCED ? text : "0");
    h.append(num);
    if (unit) h.append(el("span", { class: "unit" + (unit.length <= 2 ? " inline" : "") }, unit));
    h._count = () => {
      if (REDUCED) return;
      const t0 = performance.now(), D = 900;
      const step = now => {
        const p = Math.min(1, (now - t0) / D), e = 1 - Math.pow(1 - p, 3);
        num.textContent = opts.compact && p < 1 ? compact(n * e) : p < 1 ? fmt(n * e) : text;
        if (p < 1) requestAnimationFrame(step);
      };
      requestAnimationFrame(step);
    };
    return h;
  }
  const heroText = (t, cls) => el("h1", { class: "hero " + lenClass(t) + " " + (cls || "") }, t);

  /* ---------- charts ---------- */
  function baseBars(values, labels, hi, opts = {}) {
    const W = 320, H = opts.h || 110, pad = 18, lblH = 16;
    const n = values.length, max = Math.max(1, ...values), gap = n > 12 ? 2 : 5, bw = (W - gap * (n - 1)) / n;
    const g = svg("svg", { viewBox: `0 0 ${W} ${H}`, class: "bars", role: "img", "aria-label": opts.label || "" });
    values.forEach((v, i) => {
      const h = Math.max(v ? 3 : 0, (v / max) * (H - pad - lblH));
      const x = i * (bw + gap), y = H - lblH - h;
      const r = svg("rect", { class: "bar" + (i === hi ? " hi" : ""), x, y, width: bw, height: h, rx: Math.min(3, bw / 2) });
      r.append(svg("title", {}, `${labels[i] || i}: ${fmt(v)}`));
      g.append(r);
      if (i === hi && v) g.append(svg("text", { class: "val", x: x + bw / 2, y: y - 5, "text-anchor": "middle" }, compact(v)));
      if (labels[i] != null && labels[i] !== "") g.append(svg("text", { x: i === 0 ? x : i === n - 1 ? x + bw : x + bw / 2, y: H - 3, "text-anchor": i === 0 ? "start" : i === n - 1 ? "end" : "middle" }, labels[i]));
    });
    g.append(svg("line", { class: "base", x1: 0, x2: W, y1: H - lblH + .5, y2: H - lblH + .5 }));
    return el("div", { class: "viz" }, g);
  }
  const MONTH_IDX = (() => { const a = parseDate(RANGE.start), b = parseDate(RANGE.end), out = [];
    for (let y = a.getFullYear(), m = a.getMonth(); (y < b.getFullYear() || (y === b.getFullYear() && m <= b.getMonth())) && out.length < 12; m === 11 ? (y++, m = 0) : m++) out.push(m);
    return out; })();

  function stackedShares(parts) {
    const wrap = el("div", { class: "viz" });
    const bar = el("div", { class: "stack", role: "img", "aria-label": parts.map(p => `${p.name} ${pct(p.share)}`).join(", ") });
    const steps = [1, .8, .64, .52, .42, .36, .32, .3, .28];
    parts.forEach((p, i) => bar.append(el("span", { style: `flex:${Math.max(p.share, .004)};opacity:${steps[Math.min(i, steps.length - 1)]}`, title: `${p.name} ${pct(p.share)}` })));
    const legend = el("ul", { class: "legend" });
    parts.slice(0, 6).forEach((p, i) => legend.append(el("li", {}, el("span", { class: "sw", style: `opacity:${steps[Math.min(i, steps.length - 1)]}` }), el("span", { class: "n" }, p.name), el("span", { class: "p" }, pct(p.share)))));
    wrap.append(bar, legend);
    return wrap;
  }

  function board(items, key, opts = {}) {
    const max = Math.max(1, ...items.map(i => i[key]));
    const ul = el("ul", { class: "board" + (opts.compact ? " compact" : "") });
    items.forEach((it, i) => ul.append(el("li", {},
      el("span", { class: "rk" }, String(i + 1).padStart(2, "0")),
      el("span", { class: "nm" }, it.name),
      el("span", { class: "ct" }, opts.fmt ? opts.fmt(it) : fmt(it[key])),
      el("span", { class: "bar" }, el("i", { style: `width:${(it[key] / max) * 100}%;animation-delay:${200 + i * 70}ms` })))));
    return ul;
  }

  function cloud(words) {
    const max = Math.max(1, ...words.map(w => w[1]));
    const wrap = el("div", { class: "cloud" });
    words.slice(0, 26).forEach(([w, c]) => {
      const r = Math.sqrt(c / max), s = r > .85 ? 5 : r > .6 ? 4 : r > .4 ? 3 : r > .25 ? 2 : 1;
      wrap.append(el("span", { class: "s" + s, title: `${w}: ${fmt(c)} commits` }, w));
    });
    return el("div", { class: "viz" }, wrap);
  }

  function baseHeatmap(byDay, peakDate) {
    const start = parseDate(RANGE.start), end = parseDate(RANGE.end);
    const startCol = (start.getDay() + 6) % 7; // Monday-first
    const grid = el("div", { class: "heat", role: "img", "aria-label": "Commits per day" });
    const months = el("div", { class: "heat-months" });
    const vals = Object.values(byDay); const max = Math.max(1, ...vals);
    const lvl = v => !v ? "" : v >= max * .75 ? "l4" : v >= max * .4 ? "l3" : v > 1 || max <= 2 ? "l2" : "l1";
    for (let i = 0; i < startCol; i++) grid.append(el("i", { class: "hidden" }));
    const cells = [];
    for (let d = new Date(start); d <= end; d.setDate(d.getDate() + 1)) {
      const key = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
      const v = byDay[key] || 0;
      cells.push(el("i", { class: lvl(v) + (key === peakDate ? " peak" : ""), title: `${key}: ${v} ${plural(v, "commit")}` }));
      if (d.getDate() === 1) months.append(el("span", { style: `grid-column:${Math.floor((cells.length - 1 + startCol) / 7) + 1}` }, MONTHS_S[d.getMonth()][0]));
    }
    grid.append(...cells);
    const cols = Math.ceil((cells.length + startCol) / 7);
    grid.style.gridAutoFlow = "column"; grid.style.gridTemplateRows = "repeat(7, 1fr)"; grid.style.gridTemplateColumns = `repeat(${cols}, 1fr)`;
    months.style.gridTemplateColumns = `repeat(${cols}, 1fr)`;
    return el("div", { class: "viz" }, months, grid);
  }

  const tiles = items => el("div", { class: "tiles" }, items.map(([v, k]) => el("div", { class: "tile" }, el("div", { class: "v" }, v), el("div", { class: "k" }, k))));
  const ref = (label, r, showSubject) => el("div", { class: "ref" }, el("div", { class: "d" }, `${label} · ${shortDate(r.date)}`), showSubject && r.subject ? el("div", { class: "s clamp2" }, r.subject) : null);

  /* ---------- theme hook context ---------- */
  const CTX = { el, svg, fmt, compact, pct, esc, V, Vt, tpl, plural, firstName, parseDate, shortDate, longDate, hour12,
    MONTHS, MONTHS_S, DAYS, MONTH_IDX, RANGE, FULL, PERIOD, YEAR, NAME, REDUCED, META, REPO, PEOPLE, THEME,
    archetypeOf, personaOf, lenClass, heroText, stackedShares, board, cloud, tiles, ref };
  const hook = (name, fallback) => (...args) => {
    if (typeof HOOKS[name] !== "function") return fallback(...args);
    try { return HOOKS[name](...args, CTX, fallback); }
    catch (err) { console.error(`gitstalgia: theme hook ${name} failed`, err); return fallback(...args); }
  };
  const heroNum = (n, unit, opts) => hook("heroNum", baseHeroNum)(n, unit, opts || {});
  const bars = (values, labels, hi, opts) => hook("bars", baseBars)(values, labels, hi, opts || {});
  const heatmap = (byDay, peak) => hook("heatmap", baseHeatmap)(byDay, peak);
  const monthBars = (vals, hi) => bars(MONTH_IDX.map(i => vals[i]), MONTH_IDX.map(i => MONTH_IDX.length <= 8 ? MONTHS_S[i] : MONTHS_S[i][0]), MONTH_IDX.indexOf(hi), { label: "Commits by month" });
  const hourBars = (vals, hi) => bars(vals, Array.from({ length: 24 }, (_, i) => [0, 6, 12, 18].includes(i) ? hour12(i).replace("midnight", "12am") : ""), hi, { label: "Commits by hour of day" });
  Object.assign(CTX, { heroNum, bars, heatmap, monthBars, hourBars });

  /* ---------- copy helpers ---------- */
  const typeMix = types => {
    const total = Object.values(types).reduce((a, b) => a + b, 0) || 1;
    const named = [["fix", "fixes"], ["feat", "features"], ["docs", "docs"], ["test", "tests"], ["perf", "perf"], ["ci", "CI"], ["refactor", "refactors"], ["revert", "reverts"]]
      .map(([k, l]) => [l, types[k] || 0]).filter(x => x[1] > 0).sort((a, b) => b[1] - a[1]).slice(0, 3);
    return named.map(([l, n]) => `<b>${Math.round(n / total * 100)}%</b> ${l}`).join(" · ");
  };

  /* ---------- repo deck ---------- */
  function repoSlides() {
    const S = [], R = REPO, msgs = META.show_messages;
    const add = (fn) => { const s = fn(); if (s) S.push(s); };

    add(() => ({ id: "cover", render: () => [
      eyebrow(V("cover.eyebrow")),
      heroText(NAME, "accent"),
      lede(V("cover.lede")),
      spacer(),
      foot(V("cover.foot", { commits: R.commits, authors: R.authors })),
      el("div", { class: "btn-row ui" },
        el("button", { class: "btn", onclick: () => player.next() }, Vt("cover.play")),
        el("button", { class: "btn ghost", onclick: () => player.goId("picker") }, Vt("cover.find"))),
    ]}));

    add(() => ({ id: "headline", render: () => [
      eyebrow(V("headline.eyebrow")),
      heroNum(R.commits, Vt("headline.unit", { commits: R.commits })),
      lede(V("headline.lede", { authors: R.authors, tz: R.timezones.count > 1 ? V("headline.tz", { zones: R.timezones.count }) : "" })),
      spacer(),
      foot([R.prs && Math.abs(R.prs - R.commits) / R.commits > 0.01 ? V("headline.prs", { n: R.prs }) : null, R.merges ? V("headline.merges", { n: R.merges }) : null, V("headline.files", { n: R.files_touched })].filter(Boolean).join(" · ")),
    ]}));

    add(() => {
      const bm = R.by_month, hi = bm.indexOf(Math.max(...bm)), quiet = R.quietest_month;
      return { id: "rhythm", render: () => [
        eyebrow(V("rhythm.eyebrow")),
        heroText(MONTHS[hi]),
        lede(V("rhythm.lede", { commits: bm[hi], quiet: quiet && quiet !== MONTHS[hi] ? V("rhythm.quiet", { month: quiet }) : "" })),
        monthBars(bm, hi),
        spacer(),
      ]};
    });

    add(() => R.busiest_day && { id: "bigday", render: () => [
      eyebrow(V("bigday.eyebrow")),
      heroText(longDate(R.busiest_day.date).replace(/^(\w+) /, "$1\n")),
      lede(V("bigday.lede", { commits: R.busiest_day.commits })),
      spacer(),
      msgs && R.busiest_day.subject ? foot(V("bigday.foot", { subject: q(R.busiest_day.subject) }), "clamp2") : null,
    ]});

    add(() => R.longest_streak.days > 1 && { id: "streak", render: () => [
      eyebrow(V("streak.eyebrow")),
      heroNum(R.longest_streak.days, Vt("streak.unit", { n: R.longest_streak.days })),
      lede(V(R.longest_streak.days >= 300 ? "streak.lede_long" : "streak.lede", { start: shortDate(R.longest_streak.start), end: shortDate(R.longest_streak.end) })),
      spacer(),
      R.holiday_commits.new_year ? foot(V("streak.newyear", { n: R.holiday_commits.new_year }) + (R.holiday_commits.christmas ? V("streak.christmas", { n: R.holiday_commits.christmas }) : "")) : null,
    ]});

    add(() => {
      const bh = R.by_hour, hi = bh.indexOf(Math.max(...bh));
      const night = R.night_share;
      return { id: "clocks", render: () => [
        eyebrow(V("clocks.eyebrow")),
        night > 0 ? heroNum(Math.round(night * 100), "%") : heroText(Vt("clocks.none")),
        lede(V(night > 0 ? "clocks.lede" : "clocks.lede_none", { peak: hour12(hi) })),
        hourBars(bh, hi),
        tiles([[pct(R.weekend_share), Vt("clocks.weekends")], [`${fmt(R.timezones.span_hours)}h`, Vt("clocks.spread")]]),
        spacer(),
      ]};
    });

    add(() => R.words && R.words.length > 3 && { id: "words", render: () => [
      eyebrow(V("words.eyebrow")),
      heroText(`“${R.words[0][0]}”`),
      lede(V("words.lede", { n: R.words[0][1] })),
      cloud(R.words.slice(1)),
      spacer(),
      foot(V("words.foot", { mix: typeMix(R.types) }) + (R.reverts ? V("words.reverts", { n: R.reverts }) : "")),
    ]});

    add(() => R.languages.length > 0 && { id: "languages", render: () => [
      eyebrow(V("languages.eyebrow")),
      heroText(R.languages[0].name),
      lede(V("languages.lede", { share: pct(R.languages[0].share), second: R.languages[1] ? V("languages.second", { lang: R.languages[1].name, share: pct(R.languages[1].share) }) : "" })),
      stackedShares(R.languages),
      spacer(),
      foot(V("languages.foot", { added: compact(R.lines.added), removed: compact(R.lines.removed), net: (R.lines.net >= 0 ? "+" : "−") + compact(Math.abs(R.lines.net)) })),
    ]});

    add(() => R.directories && R.directories.length > 1 && { id: "hotspots", render: () => [
      eyebrow(V("hotspots.eyebrow")),
      heroText(R.directories[0].name + "/", "mono"),
      lede(V("hotspots.lede", { share: pct(R.directories[0].share) })),
      board(R.directories.slice(0, 6), "share", { fmt: d => pct(d.share) }),
      spacer(),
    ]});

    add(() => R.ai_assist && R.ai_assist.commits > 0 && { id: "ai", render: () => [
      eyebrow(V("ai.eyebrow")),
      heroNum(Math.round(R.ai_assist.share * 100), "%"),
      lede(V("ai.lede", { commits: R.ai_assist.commits })),
      board(R.ai_assist.top, "commits"),
      spacer(),
      R.ai_assist.top.reduce((a, t) => a + t.commits, 0) > R.ai_assist.commits ? foot(V("ai.foot")) : null,
    ]});

    add(() => (R.bots.share >= 0.01 || R.bots.commits >= 50) && { id: "robots", render: () => [
      eyebrow(V("robots.eyebrow")),
      heroNum(R.bots.commits, Vt("robots.unit", { commits: R.bots.commits })),
      lede(V("robots.lede", { share: pct(R.bots.share) })),
      spacer(),
    ]});

    add(() => R.newcomers && R.newcomers.count > 0 && { id: "newcomers", render: () => [
      eyebrow(V("newcomers.eyebrow")),
      heroNum(R.newcomers.count, Vt("newcomers.unit", { n: R.newcomers.count })),
      lede(V("newcomers.lede")),
      spacer(),
      foot(V("newcomers.foot", { names: R.newcomers.names.map(esc).join(", ") })),
    ]});

    add(() => ({ id: "shoutouts", render: () => {
      const out = [eyebrow(V("shoutouts.eyebrow")), heroText(Vt("shoutouts.hero"), "accent")];
      out.push(el("p", { class: "board-title" }, Vt("shoutouts.commits")), board(R.top_committers, "commits"));
      if (R.top_reviewers.length) out.push(el("p", { class: "board-title" }, Vt("shoutouts.reviews")), board(R.top_reviewers.slice(0, 3), "reviews", { compact: true }));
      if (R.top_coauthor_pairs.length) { const d = R.top_coauthor_pairs[0]; out.push(el("p", { class: "board-title" }, Vt("shoutouts.duo")), foot(V("shoutouts.duo_lede", { a: d.names[0], b: d.names[1], commits: d.commits }))); }
      out.push(spacer());
      return out;
    }}));

    add(() => R.tags.length > 0 && { id: "shipped", render: () => [
      eyebrow(V("shipped.eyebrow")),
      heroNum(R.tags.length, Vt("shipped.unit", { n: R.tags.length })),
      lede((() => { const finals = R.tags.filter(t => !/rc|alpha|beta|dev|pre/i.test(t.name)); const T = finals.length ? finals : R.tags;
        return V("shipped.lede", { first: T[0].name, month: MONTHS[parseDate(T[0].date).getMonth()], last: T[T.length - 1].name }); })()),
      el("div", { class: "chips" }, R.tags.slice(-8).map(t => el("span", {}, t.name)), R.tags.length > 8 ? el("span", {}, Vt("shipped.more", { n: R.tags.length - 8 })) : null),
      spacer(),
    ]});

    add(() => ({ id: "picker", render: () => pickerSlide() }));

    add(() => ({ id: "outro", render: () => [
      eyebrow(V("outro.eyebrow")),
      heroText(`${NAME} ${FULL ? YEAR : ""}`.trim(), "accent"),
      lede(V("outro.lede", { commits: R.commits, authors: R.authors, span: FULL ? "one year" : PERIOD })),
      spacer(),
      el("div", { class: "btn-row ui" },
        el("button", { class: "btn", onclick: () => player.goId("picker") }, Vt("outro.find")),
        el("button", { class: "btn ghost", onclick: () => player.go(0) }, Vt("outro.replay"))),
      foot(V("outro.foot", { date: META.generated_at })),
    ]}));
    return S;
  }

  /* ---------- picker ---------- */
  function pickerSlide() {
    const input = el("input", { type: "search", id: "who", placeholder: Vt("picker.placeholder"), autocomplete: "off", spellcheck: "false", "aria-label": "Your name" });
    const list = el("ul", { role: "listbox" });
    const hint = el("p", { class: "hint" }, Vt("picker.hint"));
    let active = 0, shown = [];
    const render = () => {
      const qv = input.value.trim().toLowerCase();
      if (!qv) shown = PEOPLE.slice(0, 8);
      else if (qv.includes("@")) { const h = fnv1a32(qv); shown = PEOPLE.filter(p => p.email_hashes.includes(h)); }
      else {
        const starts = PEOPLE.filter(p => p.name.toLowerCase().startsWith(qv));
        const words = PEOPLE.filter(p => !starts.includes(p) && p.name.toLowerCase().split(/\s+/).some(w => w.startsWith(qv)));
        const inc = PEOPLE.filter(p => !starts.includes(p) && !words.includes(p) && p.name.toLowerCase().includes(qv));
        shown = [...starts, ...words, ...inc].slice(0, 8);
      }
      active = 0;
      list.replaceChildren(...shown.map((p, i) => el("li", { role: "option" }, el("button", { class: i === active ? "active" : "", onclick: () => pick(p) }, p.name, el("span", { class: "c" }, Vt("picker.commits", { n: p.commits }))))));
      hint.textContent = !qv ? Vt("picker.hint") : shown.length ? Vt("picker.count", { n: PEOPLE.length, top: shown.length === 8 ? V("picker.top", { n: 8 }) : "" }) : qv.includes("@") ? Vt("picker.no_email") : Vt("picker.no_name");
    };
    const pick = p => { location.hash = "#me=" + encodeURIComponent(p.name); };
    input.addEventListener("input", render);
    input.addEventListener("keydown", e => {
      if (e.key === "ArrowDown") { active = Math.min(shown.length - 1, active + 1); e.preventDefault(); }
      else if (e.key === "ArrowUp") { active = Math.max(0, active - 1); e.preventDefault(); }
      else if (e.key === "Enter") { if (shown[active]) pick(shown[active]); e.preventDefault(); return; }
      else return;
      [...list.querySelectorAll("button")].forEach((b, i) => b.classList.toggle("active", i === active));
      e.stopPropagation();
    });
    input.addEventListener("keyup", e => e.stopPropagation());
    render();
    return [
      eyebrow(V("picker.eyebrow")),
      heroText(Vt("picker.hero")),
      el("div", { class: "picker ui" }, input, hint, list),
      spacer(),
      el("div", { class: "btn-row ui" }, el("button", { class: "link", onclick: () => player.next() }, Vt("picker.browse"))),
    ];
  }

  /* ---------- personal deck ---------- */
  function personSlides(p) {
    const S = [], msgs = META.show_messages, first = firstName(p.name), many = PEOPLE.length >= 10;
    const add = fn => { const s = fn(); if (s) S.push(s); };
    const cameo = p.commits <= 2;
    const arch = archetypeOf(p), persona = personaOf(p);

    add(() => ({ id: "hello", render: () => [
      eyebrow(V("hello.eyebrow", { brand: brandHtml() })),
      heroText(Vt("hello.hero", { first })),
      lede(V(cameo ? "hello.lede_cameo" : "hello.lede", { first })),
      spacer(),
      foot(V("hello.switch", { link: `<button class="link" id="switch">${esc(Vt("hello.switch_link"))}</button>` })),
    ]}));

    add(() => ({ id: "number", render: () => [
      eyebrow(V("number.eyebrow")),
      heroNum(p.commits, Vt("number.unit", { n: p.commits })),
      lede(cameo ? V("number.lede_cameo", { people: PEOPLE.length })
         : many ? V("number.lede_rank", { percentile: p.percentile, people: PEOPLE.length, ranknote: p.rank <= 3 ? V("number.rank", { rank: p.rank }) : "" })
         : V("number.lede_share", { share: pct(p.share) })),
      p.commits >= 3 ? monthBars(p.by_month, p.by_month.indexOf(Math.max(...p.by_month))) : null,
      spacer(),
      many && p.commits >= 3 ? foot(V("number.foot", { share: pct(p.share), prs: p.prs })) : null,
    ]}));

    add(() => ({ id: "footprint", render: () => [
      eyebrow(V("footprint.eyebrow")),
      heroNum(p.lines.added + p.lines.removed, Vt("footprint.unit"), { compact: true }),
      lede(V("footprint.lede", { added: p.lines.added, removed: p.lines.removed, files: p.files })),
      p.biggest_commit ? ref(Vt("footprint.biggest"), p.biggest_commit, msgs) : null,
      p.biggest_commit ? foot(V("footprint.foot", { lines: p.biggest_commit.lines })) : null,
      spacer(),
    ]}));

    add(() => !cameo && { id: "glance", render: () => [
      eyebrow(V("glance.eyebrow")),
      heroNum(p.active_days, Vt("glance.unit", { n: p.active_days })),
      lede(V("glance.lede", { date: shortDate(p.busiest_day.date), commits: p.busiest_day.commits })),
      heatmap(p.by_day, p.busiest_day && p.busiest_day.date),
      spacer(),
    ]});

    add(() => ({ id: "rhythm", render: () => [
      eyebrow(V("myrhythm.eyebrow")),
      heroText(persona.title),
      lede(persona.blurb),
      p.commits >= 3 ? hourBars(p.by_hour, p.favorite_hour) : null,
      spacer(),
      foot(V("myrhythm.foot", { day: DAYS[p.favorite_weekday], hour: hour12(p.favorite_hour) })),
    ]}));

    add(() => !cameo && p.longest_streak.days >= 2 && { id: "streak", render: () => [
      eyebrow(V("mystreak.eyebrow")),
      heroNum(p.longest_streak.days, Vt("mystreak.unit", { n: p.longest_streak.days })),
      lede(V("mystreak.lede", { start: shortDate(p.longest_streak.start), end: shortDate(p.longest_streak.end), sleep: p.longest_streak.days >= 14 ? V("mystreak.sleep") : "" })),
      spacer(),
    ]});

    add(() => p.languages.length > 0 && { id: "languages", render: () => [
      eyebrow(V("mylanguages.eyebrow")),
      heroText(p.languages[0].name),
      lede(V("mylanguages.lede", { share: pct(p.languages[0].share), others: p.languages.length > 2 ? V("mylanguages.others", { n: p.languages.length - 1 }) : "" })),
      stackedShares(p.languages),
      p.directories && p.directories.length ? foot(V("mylanguages.foot", { dirs: p.directories.slice(0, 3).map(d => esc(d.name) + "/").join("</b>, <b>") })) : null,
      spacer(),
    ]});

    add(() => {
      const words = (p.top_words || []).slice();
      const repoTop = REPO.words && REPO.words[0] ? REPO.words[0][0] : null;
      if (words.length > 1 && words[0][0] === repoTop) words.push(words.shift()); // everyone says "fix"; lead with what is yours
      if (!words.length && !Object.values(p.types).some(Boolean)) return null;
      return { id: "words", render: () => [
        eyebrow(V("mywords.eyebrow")),
        words.length ? heroText(`“${words[0][0]}”`) : heroText(Vt("mywords.mix")),
        lede(words.length ? V("mywords.lede", { n: words[0][1] }) : V("mywords.lede_mix")),
        words.length > 1 ? cloud(words.slice(1)) : null,
        spacer(),
        foot(V("mywords.foot", { mix: typeMix(p.types) || V("mywords.free") })),
      ]};
    });

    add(() => (p.coauthors.length || p.ai_assisted || p.reviews_given) && { id: "people", render: () => {
      const out = [eyebrow(V("people.eyebrow"))];
      if (p.coauthors.length) {
        const rest = p.coauthors.slice(1);
        out.push(heroText(firstName(p.coauthors[0].name)), lede(V("people.coauthor", { commits: p.coauthors[0].commits,
          others: rest.length ? V("people.others", { names: rest.map(c => `<b>${esc(firstName(c.name))}</b>`).join(" and "), were: rest.length > 1 ? "were" : "was" }) : "" })));
      } else if (p.reviews_given) {
        out.push(heroNum(p.reviews_given, Vt("people.reviews_unit", { n: p.reviews_given })), lede(V("people.reviews", { n: p.reviews_given })));
      } else {
        out.push(heroNum(p.ai_assisted, Vt("people.ai_unit", { n: p.ai_assisted })), lede(V("people.ai", { share: pct(p.ai_assisted / p.commits) })));
      }
      out.push(spacer());
      const bits = [];
      if (p.coauthors.length && p.reviews_given) bits.push(V("people.foot_reviews", { n: p.reviews_given }));
      if (p.coauthors.length && p.ai_assisted) bits.push(V("people.foot_ai", { n: p.ai_assisted, share: pct(p.ai_assisted / p.commits) }));
      if (bits.length) out.push(foot(bits.join(" ")));
      return out;
    }});

    add(() => p.first_commit && { id: "firsts", render: () => [
      eyebrow(V("firsts.eyebrow")),
      heroText(Vt(p.is_newcomer ? "firsts.welcome" : "firsts.hero")),
      p.is_newcomer ? el("div", {}, el("span", { class: "badge" }, Vt("firsts.badge"))) : lede(V("firsts.lede")),
      ref(Vt("firsts.first"), p.first_commit, msgs),
      p.last_commit && p.last_commit.date !== p.first_commit.date ? ref(Vt("firsts.last"), p.last_commit, msgs) : null,
      spacer(),
    ]});

    add(() => ({ id: "archetype", cls: "reveal pending",
      onEnter: node => setTimeout(() => node.classList.remove("pending"), REDUCED ? 0 : 700),
      render: () => [
        eyebrow(V("archetype.eyebrow")),
        el("div", { class: "mask", "aria-hidden": "true" }, Vt("archetype.mask")),
        heroText(arch.title, "accent"),
        lede(arch.blurb),
        spacer(),
      ]}));

    add(() => ({ id: "share", render: () => shareSlide(p) }));
    S.forEach(s => { s.person = p; });
    return S;
  }

  /* ---------- share card ---------- */
  function shareStats(p) {
    return [
      [fmt(p.commits), Vt("share.k_commits", { n: p.commits })],
      [compact(p.lines.added + p.lines.removed), Vt("share.k_lines")],
      [fmt(p.active_days), Vt("share.k_days")],
      [p.longest_streak.days + "d", Vt("share.k_streak")],
      [p.languages[0] ? p.languages[0].name : "—", Vt("share.k_lang")],
      [personaOf(p).title, Vt("share.k_rhythm")],
    ];
  }
  function shareText(p) {
    return Vt("share.text", { commits: p.commits, lines: compact(p.lines.added + p.lines.removed), days: p.active_days, archetype: archetypeOf(p).title, persona: personaOf(p).title });
  }
  function baseShareCard(p) {
    const arch = archetypeOf(p);
    return el("div", { class: "share", id: "sharecard" },
      el("p", { class: "eyebrow", html: `${brandHtml()} · ${esc(PERIOD)}` }),
      el("div", { class: "name" }, p.name),
      el("div", { class: "arch" }, arch.title),
      el("div", { class: "blurb", html: arch.blurb }),
      el("div", { class: "grid" }, shareStats(p).map(([v, k]) => el("div", {}, el("div", { class: "v" }, v), el("div", { class: "k" }, k)))),
      el("div", { class: "brand" }, Vt("share.brand")));
  }
  Object.assign(CTX, { shareStats, shareText, baseShareCard });
  function shareSlide(p) {
    const card = hook("shareCard", baseShareCard)(p);
    const copyBtn = el("button", { class: "btn small", onclick: () => copy(shareText(p), Vt("toast.copied")) }, Vt("share.copy"));
    const linkBtn = el("button", { class: "btn small ghost", onclick: () => copy(location.href.replace(/&s=\d+$/, ""), Vt("toast.link")) }, Vt("share.link"));
    const pngBtn = el("button", { class: "btn small ghost", onclick: () => downloadPng(p) }, Vt("share.png"));
    return [
      eyebrow(V("share.eyebrow")),
      card,
      el("div", { class: "btn-row ui" }, copyBtn, pngBtn, linkBtn),
      spacer(),
      el("div", { class: "btn-row ui" },
        el("button", { class: "btn ghost small", onclick: () => { location.hash = "#repo&s=1"; } }, Vt("share.repo")),
        el("button", { class: "btn ghost small", onclick: () => { location.hash = "#pick"; } }, Vt("share.other"))),
    ];
  }
  function copy(text, msg) {
    const done = () => toast(msg);
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(done, () => fallbackCopy(text, done));
    else fallbackCopy(text, done);
  }
  function fallbackCopy(text, done) {
    const ta = el("textarea", { style: "position:fixed;opacity:0", readonly: true }, text);
    document.body.append(ta); ta.select();
    try { document.execCommand("copy"); done(); } catch { toast("Copy failed — select the text manually"); }
    ta.remove();
  }
  let toastEl;
  function toast(msg) {
    if (!toastEl) { toastEl = el("div", { class: "toast", role: "status" }); document.querySelector(".card").append(toastEl); }
    toastEl.textContent = msg; toastEl.classList.add("show");
    clearTimeout(toastEl._t); toastEl._t = setTimeout(() => toastEl.classList.remove("show"), 1800);
  }

  /* PNG painter. Default reads the theme's --share-* tokens; themes may supply their own painter. */
  const cssVar = (name, fallback) => (getComputedStyle(document.documentElement).getPropertyValue(name) || "").trim() || fallback;
  function wrapText(ctx, text, maxW, size, weight, family) {
    ctx.font = `${weight} ${size}px ${family}`;
    const words = String(text).split(" "), lines = []; let cur = "";
    for (const w of words) { const t = cur ? cur + " " + w : w; if (ctx.measureText(t).width > maxW && cur) { lines.push(cur); cur = w; } else cur = t; }
    if (cur) lines.push(cur); return lines;
  }
  /* shrink a font size until text fits a width (painters use it for long stat values and titles) */
  function fitText(ctx, text, maxW, size, minSize, weight, family) {
    for (let sz = size; sz >= minSize; sz -= 2) { ctx.font = `${weight} ${sz}px ${family}`; if (ctx.measureText(String(text)).width <= maxW) return sz; }
    return minSize;
  }
  function baseShareCanvas(p) {
    const W = 1080, H = 1350, c = document.createElement("canvas"); c.width = W; c.height = H;
    const ctx = c.getContext("2d");
    const bg1 = cssVar("--share-bg1", "#5a2fd0"), bg2 = cssVar("--share-bg2", "#1f6bff"), fg = cssVar("--share-fg", "#f6f3ff");
    const accent = cssVar("--share-accent", "#ffd166"), family = cssVar("--share-font", cssVar("--font", "system-ui, sans-serif"));
    const grad = ctx.createLinearGradient(0, 0, W, H); grad.addColorStop(0, bg1); grad.addColorStop(1, bg2);
    ctx.fillStyle = grad; ctx.fillRect(0, 0, W, H);
    if (cssVar("--share-glow", "1") !== "0") {
      ctx.globalAlpha = .3; const glow = ctx.createRadialGradient(W, H, 0, W, H, 900); glow.addColorStop(0, accent); glow.addColorStop(1, "rgba(0,0,0,0)");
      ctx.fillStyle = glow; ctx.fillRect(0, 0, W, H); ctx.globalAlpha = 1;
    }
    const font = (w, s) => `${w} ${s}px ${family}`;
    const dim = a => { ctx.globalAlpha = a; }, pad = 84; let y = 150;
    const arch = archetypeOf(p);
    ctx.fillStyle = fg; dim(.75); ctx.font = font(800, 30); ctx.letterSpacing = "5px";
    ctx.fillText(`${NAME} · ${PERIOD}`.toUpperCase(), pad, y); ctx.letterSpacing = "0px"; dim(1);
    y += 110;
    const nameLines = wrapText(ctx, p.name, W - pad * 2, 104, 800, family); ctx.font = font(800, 104);
    for (const ln of nameLines) { ctx.fillText(ln, pad, y); y += 108; }
    y += 30; ctx.fillStyle = accent;
    const archLines = wrapText(ctx, arch.title, W - pad * 2, 84, 800, family); ctx.font = font(800, 84);
    for (const ln of archLines) { ctx.fillText(ln, pad, y); y += 90; }
    y += 6; ctx.fillStyle = fg; dim(.86); ctx.font = font(600, 32);
    for (const ln of wrapText(ctx, strip(arch.blurb), W - pad * 2, 32, 600, family)) { ctx.fillText(ln, pad, y); y += 42; }
    dim(1);
    const stats = shareStats(p), colW = (W - pad * 2) / 2, rows = Math.ceil(stats.length / 2);
    const rowH = 150, top = Math.max(y + 110, H - 170 - rowH * (rows - 1) - 60);
    ctx.fillStyle = accent; ctx.fillRect(pad, top - 90, W - pad * 2, 3);
    stats.forEach(([v, k], i) => {
      const x = pad + (i % 2) * colW, yy = top + Math.floor(i / 2) * rowH;
      ctx.fillStyle = fg; ctx.font = font(800, fitText(ctx, v, colW - 30, 72, 30, 800, family)); ctx.fillText(String(v), x, yy);
      dim(.85); ctx.font = font(800, 24); ctx.letterSpacing = "3px"; ctx.fillText(k.toUpperCase(), x, yy + 42); ctx.letterSpacing = "0px"; dim(1);
    });
    dim(.7); ctx.font = font(800, 24); ctx.letterSpacing = "4px";
    ctx.fillText(Vt("share.brand").toUpperCase(), pad, H - 90); ctx.letterSpacing = "0px"; dim(1);
    return c;
  }
  Object.assign(CTX, { wrapText, fitText, cssVar, baseShareCanvas, strip });
  const renderShareCanvas = p => hook("shareCanvas", baseShareCanvas)(p);
  function downloadPng(p) {
    renderShareCanvas(p).toBlob(blob => {
      if (!blob) { toast("Couldn't render the image"); return; }
      const a = el("a", { href: URL.createObjectURL(blob), download: `${NAME}-${FULL ? YEAR : RANGE.start + "-" + RANGE.end}-${p.name}.png`.replace(/[^\w.\-]+/g, "-") });
      document.body.append(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 2000);
      toast(Vt("toast.png"));
    }, "image/png");
  }

  /* ---------- progress indicators ---------- */
  function routeProgress(n) {
    // a dotted sea route with one island per slide and a marker that sails along it
    const W = 400, H = 28, box = el("div", { class: "route", "aria-hidden": "true" });
    const g = svg("svg", { viewBox: `0 0 ${W} ${H}`, preserveAspectRatio: "none" });
    const xs = Array.from({ length: n }, (_, i) => 12 + (W - 24) * (n > 1 ? i / (n - 1) : 0));
    const ys = xs.map((_, i) => 14 + (i % 2 ? 5 : -5));
    const d = xs.map((x, i) => `${i ? "L" : "M"}${x.toFixed(1)} ${ys[i]}`).join(" ");
    g.append(svg("path", { d, class: "sea" }));
    xs.forEach((x, i) => g.append(svg("circle", { cx: x, cy: ys[i], r: 3.2, class: "isle", "data-i": i })));
    const ship = svg("path", { class: "ship", d: "M-7 2 L7 2 L4 6 L-4 6 Z M0 2 L0 -8 L5 -3 L0 -3" });
    g.append(ship); box.append(g);
    box._update = i => {
      g.querySelectorAll(".isle").forEach((c, k) => { c.classList.toggle("done", k < i); c.classList.toggle("now", k === i); });
      ship.setAttribute("transform", `translate(${xs[i] || 12} ${(ys[i] || 14) - 1})`);
    };
    return box;
  }
  function dotsProgress(n) {
    const box = el("nav", { class: "dots", "aria-label": "Slides" });
    for (let i = 0; i < n; i++) box.append(el("button", { type: "button", "aria-label": Vt("nav.slide", { i: i + 1, n }), onclick: () => player.go(i) }));
    box._update = i => [...box.children].forEach((b, k) => { b.classList.toggle("done", k < i); b.classList.toggle("now", k === i); });
    return box;
  }
  function segmentsProgress(n) {
    const box = el("div", { class: "segs", "aria-hidden": "true" });
    for (let i = 0; i < n; i++) box.append(el("span", { class: "seg" }, el("i")));
    box._update = i => [...box.children].forEach((seg, k) => { seg.classList.toggle("done", k < i); seg.classList.toggle("now", k === i); });
    return box;
  }

  /* ---------- layout engines ----------
     Each engine places slides; the player owns decks, routing and chrome. show() returns the slide node it displayed. */
  const stories = {
    tapNav: true,
    mount() {},
    reset(pl) { pl.stage.replaceChildren(); },
    show(pl, i) {
      const node = pl.build(i);
      pl.card.dataset.theme = node.dataset.theme; document.documentElement.dataset.theme = node.dataset.theme;
      for (const old of [...pl.stage.children]) {
        if (REDUCED || old.classList.contains("leave")) { old.remove(); continue; }
        old.classList.add("leave");
        setTimeout(() => old.remove(), 300);
      }
      node.classList.add("enter");
      pl.stage.append(node);
      pl.reveal(node);
      return node;
    },
  };

  const scroll = {
    tapNav: false,
    mount(pl) {
      // reveal a slide when any part of it is on screen (works for slides taller than the stage too)
      pl.observer = new IntersectionObserver(entries => {
        for (const e of entries) if (e.isIntersecting) {
          const i = Number(e.target.dataset.i);
          if (pl.scrolling && i !== pl.scrollTarget) continue;   // a smooth jump passes slides without revealing them
          pl.reveal(e.target);
        }
      }, { root: pl.stage, threshold: 0 });
      // the current slide is the one at the top edge of the stage (a reading position), pinned to the first/last at the ends
      const current = () => {
        const st = pl.stage, nodes = pl.nodes || [];
        if (!nodes.length) return -1;
        if (st.scrollTop <= 2) return 0;
        if (st.scrollTop + st.clientHeight >= st.scrollHeight - 2) return nodes.length - 1;
        const probe = st.scrollTop + Math.min(60, st.clientHeight * .1);
        return Math.max(0, nodes.findIndex(n => probe < n.offsetTop + n.offsetHeight));
      };
      let raf = 0;
      pl.stage.addEventListener("scroll", () => {
        cancelAnimationFrame(raf);
        raf = requestAnimationFrame(() => {
          const i = current();
          if (pl.scrolling) { if (i === pl.scrollTarget) pl.scrolling = false; return; }   // a jump is over when it arrives
          if (i >= 0 && i !== pl.i) pl.setCurrent(i);
        });
      }, { passive: true });
    },
    reset(pl) {
      pl.observer.disconnect();
      pl.stage.replaceChildren(...pl.deck.map((_, i) => pl.build(i)));
      pl.nodes = [...pl.stage.children];
      pl.nodes.forEach(n => pl.observer.observe(n));
      pl.stage.scrollTop = 0;
      document.documentElement.dataset.theme = pl.nodes[0] ? pl.nodes[0].dataset.theme : "";
    },
    show(pl, i, dir, silent) {
      const target = pl.nodes[i], instant = REDUCED || silent;
      pl.scrolling = true; pl.scrollTarget = i; clearTimeout(pl._scrollT);
      target.scrollIntoView({ behavior: instant ? "auto" : "smooth", block: "start" });
      pl._scrollT = setTimeout(() => { pl.scrolling = false; }, instant ? 50 : 1500);  // fallback where scrollend is missing
      pl.reveal(target);
      return target;
    },
  };

  const terminal = {
    tapNav: false,
    mount(pl) { pl.blocks = []; pl.user = (PEOPLE[0] ? "you" : "guest"); },
    reset(pl) { pl.stage.replaceChildren(); pl.blocks = []; },
    show(pl, i, dir, silent) {
      // the screen always shows blocks 0..i: append missing ones (only the last types), drop the ones past i
      while (pl.blocks.length > i + 1) pl.blocks.pop().remove();
      for (let k = pl.blocks.length; k <= i; k++) {
        const n = pl.build(k), slide = pl.deck[k];
        const block = el("section", { class: "block", "data-theme": n.dataset.theme },
          el("div", { class: "prompt", "aria-hidden": "true" }, el("span", { class: "ps1" }, `${pl.user}@git`), el("span", { class: "sep" }, ":~$ "), el("span", { class: "cmd" }, `gitstalgia ${slide.id}`), el("span", { class: "cursor" })),
          n);
        n.classList.add("out");
        pl.stage.append(block); pl.blocks.push(block);
        const animate = k === i && !REDUCED && !silent;
        if (animate) {
          const cmd = block.querySelector(".cmd"), full = cmd.textContent; cmd.textContent = "";
          n.classList.add("typing");
          let j = 0; const t = setInterval(() => { cmd.textContent = full.slice(0, ++j); if (j >= full.length) { clearInterval(t); n.classList.remove("typing"); pl.reveal(n); pl.stage.scrollTop = pl.stage.scrollHeight; } }, 22);
        } else pl.reveal(n);
      }
      pl.stage.querySelectorAll(".block .cursor").forEach((c, k, all) => c.classList.toggle("on", k === all.length - 1));
      const node = pl.blocks[i].querySelector(".slide");
      document.documentElement.dataset.theme = node.dataset.theme;
      requestAnimationFrame(() => { pl.stage.scrollTop = pl.stage.scrollHeight; });
      return node;
    },
  };

  const windows = {
    tapNav: false,
    mount(pl) {
      pl.wins = [];
      pl.taskbar = el("div", { class: "taskbar ui" },
        el("button", { class: "start", type: "button", "aria-haspopup": "true", onclick: e => { e.stopPropagation(); pl.toggleMenu(); } }, Vt("nav.menu")),
        el("div", { class: "tasks" }),
        el("div", { class: "tray" }, META.generated_at));
      pl.card.append(pl.taskbar);
    },
    reset(pl) { pl.stage.replaceChildren(); pl.wins = []; this.tasks(pl); },
    tasks(pl) {
      pl.taskbar.querySelector(".tasks").replaceChildren(...pl.wins.map(w => el("button", { type: "button", class: w.i === pl.i ? "on" : "", onclick: () => pl.go(w.i) }, w.title)));
    },
    show(pl, i) {
      for (const w of pl.wins.filter(w => w.i > i)) { w.node.remove(); }
      pl.wins = pl.wins.filter(w => w.i <= i);
      let win = pl.wins.find(w => w.i === i);
      if (!win) {
        const node = pl.build(i), n = pl.deck.length, eb = node.querySelector(".eyebrow");
        const title = eb ? eb.textContent : pl.deck[i].id;
        const frame = el("section", { class: "win", "data-theme": node.dataset.theme, style: `--k:${pl.wins.length % 5}` },
          el("div", { class: "titlebar ui" }, el("span", { class: "t" }, `${title} — ${Vt("nav.slide", { i: i + 1, n })}`),
            // closing window i closes it and everything stacked above it
            el("button", { class: "x", type: "button", "aria-label": "Close", onclick: () => pl.go(i - 1) }, "×")),
          el("div", { class: "body" }, node));
        pl.stage.append(frame); win = { i, node: frame, slide: node, title }; pl.wins.push(win);
        while (pl.wins.length > 4) pl.wins.shift().node.remove();
      }
      pl.wins.forEach(w => { w.node.classList.toggle("behind", w !== win); w.node.style.zIndex = w === win ? 10 : 1 + w.i % 8; });
      document.documentElement.dataset.theme = win.slide.dataset.theme;
      pl.reveal(win.slide);
      this.tasks(pl);
      return win.slide;
    },
  };
  const ENGINES = { stories, scroll, terminal, windows };

  /* ---------- player ---------- */
  class Player {
    constructor() {
      this.stage = document.querySelector(".stage");
      this.progressBox = document.querySelector(".progress");
      this.card = document.querySelector(".card");
      this.announcer = document.getElementById("announcer");
      this.menu = document.querySelector(".menu");
      this.deck = []; this.i = -1; this.mode = "repo"; this.person = null;
      this.engine = ENGINES[THEME.engine] || stories;
      this.progressStyle = THEME.progress || "segments";
      this.engine.mount(this);
      const INTERACTIVE = "button, a, input, textarea, select, label, .ui, .menu, .topbar, .picker, .taskbar, .titlebar";
      document.addEventListener("keydown", e => {
        if (e.target.matches("input, textarea")) return;
        const onControl = e.target.matches("button, a");
        if (e.key === "ArrowRight" || (e.key === " " || e.key === "Enter") && !onControl) { this.next(); e.preventDefault(); }
        else if (e.key === "ArrowLeft") { this.prev(); e.preventDefault(); }
        else if (e.key === "Escape") this.toggleMenu(false);
      });
      // Tap/click anywhere on the card: right two thirds forward, left third back. Controls are exempt. Stories only.
      let sx = 0, sy = 0, st = 0, swiped = false, onCtl = false;
      this.card.addEventListener("pointerdown", e => { sx = e.clientX; sy = e.clientY; st = Date.now(); swiped = false; onCtl = !!e.target.closest(INTERACTIVE); }, { passive: true });
      this.card.addEventListener("pointerup", e => {
        if (onCtl || !this.engine.tapNav) return;
        const dx = e.clientX - sx, dy = e.clientY - sy;
        if (Math.abs(dx) > 48 && Math.abs(dx) > Math.abs(dy) * 1.5 && Date.now() - st < 700) { swiped = true; dx < 0 ? this.next() : this.prev(); }
      }, { passive: true });
      this.card.addEventListener("click", e => {
        if (swiped) { swiped = false; return; }
        if (!this.engine.tapNav || e.target.closest(INTERACTIVE)) return;
        const r = this.card.getBoundingClientRect();
        (e.clientX - r.left) / r.width < 0.34 ? this.prev() : this.next();
      });
      const chip = document.querySelector(".chip-menu");
      chip.setAttribute("aria-label", Vt("nav.menu"));
      chip.addEventListener("click", e => { e.stopPropagation(); this.toggleMenu(); });
      document.addEventListener("click", e => { if (!this.menu.contains(e.target)) this.toggleMenu(false); });
      const prevA = el("button", { class: "arrow prev", "aria-label": Vt("nav.prev"), onclick: () => this.prev() }, "←");
      const nextA = el("button", { class: "arrow next", "aria-label": Vt("nav.next"), onclick: () => this.next() }, "→");
      document.getElementById("player").append(prevA, nextA);
      addEventListener("hashchange", () => this.route());
      this.route();
    }
    route() {
      const dec = v => { try { return decodeURIComponent(v); } catch { return v; } };
      const params = Object.fromEntries(location.hash.slice(1).split("&").filter(Boolean).map(kv => { const i = kv.indexOf("="); return i < 0 ? [dec(kv), true] : [dec(kv.slice(0, i)), dec(kv.slice(i + 1))]; }));
      const s = params.s != null ? parseInt(params.s, 10) || 0 : null;
      if (params.me != null) {
        const name = String(params.me).toLowerCase();
        const person = PEOPLE.find(p => p.name.toLowerCase() === name) || PEOPLE.find(p => p.email_hashes.includes(name));
        if (person) { if (this.mode !== "me" || this.person !== person) this.load("me", person); this.go(s ?? 0, true); return; }
        toast(Vt("toast.notfound"));
        this.load("repo", null); this.goId("picker", true); return;
      }
      if (params.pick != null) { if (this.mode !== "repo") this.load("repo", null); this.goId("picker", true); return; }
      if (this.mode !== "repo" || !this.deck.length) this.load("repo", null);
      this.go(s ?? (params.repo != null ? 1 : 0), true);
    }
    load(mode, person) {
      this.mode = mode; this.person = person; this.i = -1;
      this.deck = mode === "me" ? personSlides(person) : repoSlides();
      const offset = mode === "me" ? 3 : 0;
      this.deck.forEach((s, i) => { s.theme = FIXED[s.id] && (mode === "me" ? ["hello", "archetype", "share"] : ["cover", "picker", "outro"]).includes(s.id) ? FIXED[s.id] : PALETTES[(i + offset) % PALETTES.length]; });
      const n = this.deck.length;
      this.progress = this.progressStyle === "route" ? routeProgress(n) : this.progressStyle === "dots" ? dotsProgress(n) : this.progressStyle === "none" ? null : segmentsProgress(n);
      this.progressBox.replaceChildren(...(this.progress ? [this.progress] : []));
      this.progressBox.hidden = !this.progress;
      this.engine.reset(this);
    }
    /* build one slide's DOM; engines call this for the slides they need */
    build(i) {
      const slide = this.deck[i];
      const node = el("section", { class: "slide " + ["deco-a", "deco-b", "deco-c"][i % 3] + (slide.cls ? " " + slide.cls : ""), "data-theme": slide.theme, "data-id": slide.id, "data-i": i, role: "group", "aria-roledescription": "slide", "aria-label": Vt("nav.slide", { i: i + 1, n: this.deck.length }) });
      const kids = slide.render().filter(Boolean);
      if (!kids.some(k => k.classList && k.classList.contains("spacer"))) kids.push(spacer());
      node.append(el("div", { class: "spacer top" }), ...kids);
      const sw = node.querySelector("#switch"); if (sw) sw.addEventListener("click", () => { location.hash = "#pick"; });
      hook("decorate", () => {})(node, slide, i);
      return node;
    }
    /* count-ups and reveal effects, once per node; the picker gets focus the moment it is actually visible */
    reveal(node) {
      if (node._revealed) return; node._revealed = true;
      node.classList.add("seen");
      node.querySelectorAll("[class~=hero]").forEach(h => h._count && h._count());
      const slide = this.deck[Number(node.dataset.i)];
      if (slide && slide.onEnter) slide.onEnter(node);
      if (slide && slide.id === "picker") this.focusPicker(node);
    }
    focusPicker(node) {
      if (!matchMedia("(pointer:fine)").matches) return;
      setTimeout(() => { const inp = node.querySelector("input"); if (inp && inp.offsetParent !== null) inp.focus({ preventScroll: true }); }, 60);
    }
    goId(id, silent) { const i = this.deck.findIndex(s => s.id === id); if (i >= 0) this.go(i, silent); }
    next() { if (this.i < this.deck.length - 1) this.go(this.i + 1); }
    prev() { if (this.i > 0) this.go(this.i - 1); }
    go(i, silent) {
      i = Math.max(0, Math.min(this.deck.length - 1, i));
      if (i === this.i) return;
      const dir = i > this.i ? 1 : -1, prev = this.i; this.i = i;
      let node;
      try { node = this.engine.show(this, i, dir, silent); }
      catch (err) { this.i = prev; console.error("gitstalgia: slide failed to render", err); return; }
      this.afterShow(node, silent);
    }
    /* the engine moved the viewport (scroll): adopt the slide without moving again */
    setCurrent(i) { this.i = i; this.afterShow(this.nodes[i], false); }
    afterShow(node, silent) {
      const i = this.i, slide = this.deck[i];
      if (this.progress) this.progress._update(i);
      const eb = node.querySelector(".eyebrow"), hero = node.querySelector(".hero");
      this.announcer.textContent = `${eb ? eb.textContent + ". " : ""}${hero ? hero.textContent : ""}`;
      if (!silent || location.hash === "") this.syncHash();
      if (slide.id === "picker") this.focusPicker(node);
      this.toggleMenu(false);
    }
    syncHash() {
      const h = this.mode === "me" ? `#me=${encodeURIComponent(this.person.name)}&s=${this.i}` : `#repo&s=${this.i}`;
      if (location.hash !== h) history.replaceState(null, "", h);
    }
    toggleMenu(force) {
      const open = force != null ? force : this.menu.hidden;
      document.querySelector(".chip-menu").setAttribute("aria-expanded", String(open));
      if (!open) { this.menu.hidden = true; return; }
      this.menu.replaceChildren(
        el("div", { class: "meta" }, `${NAME} · ${PERIOD}`),
        el("button", { onclick: () => { location.hash = "#repo&s=1"; } }, Vt("menu.repo")),
        el("button", { onclick: () => { location.hash = "#pick"; } }, this.person ? Vt("menu.switch") : Vt("menu.find")),
        this.person ? el("button", { onclick: () => { location.hash = `#me=${encodeURIComponent(this.person.name)}&s=0`; } }, Vt("menu.replay", { first: firstName(this.person.name) })) : null,
        el("hr"),
        el("button", { onclick: () => copy(location.href, Vt("toast.link")) }, Vt("menu.copy")),
        el("button", { onclick: () => this.go(0) }, Vt("menu.restart")),
        el("div", { class: "meta" }, `${fmt(REPO.commits)} commits · ${fmt(PEOPLE.length)} people · gitstalgia ${META.tool_version}${THEME.name ? " · " + THEME.name : ""}`));
      this.menu.hidden = false;
    }
  }
  const player = new Player();
  window.gitstalgia = { player, data: DATA, theme: THEME, fnv1a32, renderShareCanvas, V, ctx: CTX };
})();
