/* Gitstalgia story player — vanilla JS, no dependencies.
   Reads the embedded JSON model and builds two decks:
     repo  : cover → repo slides → picker → outro
     me    : personal slides → share card
   Navigation: tap zones, ← → Space, swipe. Deep links: #repo&s=N, #me=<name>&s=N */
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
  const META = DATA.meta, REPO = DATA.repo, PEOPLE = DATA.people || [];
  const YEAR = META.year, NAME = META.name;
  const RANGE = META.range || { start: `${YEAR}-01-01`, end: `${YEAR}-12-31` };
  const FULL = META.full_year !== false;                 // a whole calendar year
  const PERIOD = META.period || String(YEAR);            // "2026" or "1 Apr – 30 Sep 2026"
  const THIS = FULL ? "this year" : "in this period";
  const REDUCED = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const THEMES = ["plum", "coral", "lime", "cobalt", "tangerine", "mint"];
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
  const shortDate = s => parseDate(s).toLocaleDateString("en-GB", { day: "numeric", month: "short" }).replace(/ /g, "\u00a0");
  const hour12 = h => h === 0 ? "midnight" : h === 12 ? "noon" : h < 12 ? h + "am" : (h - 12) + "pm";
  const firstName = n => (n || "").trim().split(/\s+/)[0] || n;
  const plural = (n, one, many) => n === 1 ? one : (many || one + "s");
  const lenClass = s => { const L = String(s).length; return L <= 4 ? "" : L <= 5 ? "len-5" : L <= 7 ? "len-7" : L <= 9 ? "len-9" : L <= 14 ? "len-14" : "len-99"; };

  function fnv1a32(str) {
    let h = 0x811c9dc5;
    for (const b of new TextEncoder().encode(str)) { h ^= b; h = Math.imul(h, 0x01000193) >>> 0; }
    return h.toString(16).padStart(8, "0");
  }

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
  const eyebrow = (...parts) => el("p", { class: "eyebrow" }, parts.map(t => t && t.nodeType ? t : t));
  const brand = () => el("span", { class: "brand-name" }, NAME);
  const lede = (html) => el("p", { class: "lede", html });
  const foot = (html, cls) => el("p", { class: "foot " + (cls || ""), html });
  const spacer = () => el("div", { class: "spacer" });
  const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const q = s => `<q>${esc(s)}</q>`;

  /* hero number with count-up */
  function heroNum(n, unit, opts = {}) {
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
  function bars(values, labels, hi, opts = {}) {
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
  const monthBars = (vals, hi) => bars(MONTH_IDX.map(i => vals[i]), MONTH_IDX.map(i => MONTH_IDX.length <= 8 ? MONTHS_S[i] : MONTHS_S[i][0]), MONTH_IDX.indexOf(hi), { label: "Commits by month" });
  const hourBars = (vals, hi) => bars(vals, Array.from({ length: 24 }, (_, i) => [0, 6, 12, 18].includes(i) ? hour12(i).replace("midnight", "12am") : ""), hi, { label: "Commits by hour of day" });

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

  function heatmap(byDay, peakDate) {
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

    add(() => ({ id: "cover", theme: "noir", render: () => [
      eyebrow(FULL ? `${YEAR} · year in review` : `${PERIOD} · in review`),
      heroText(NAME, "accent"),
      lede(FULL ? `Your year in commits.` : `${PERIOD}, in commits.`),
      spacer(),
      foot(`<b>${fmt(R.commits)}</b> commits · <b>${fmt(R.authors)}</b> ${plural(R.authors, "person", "people")}`),
      el("div", { class: "btn-row ui" },
        el("button", { class: "btn", onclick: () => player.next() }, FULL ? "Play the year ▸" : "Play it ▸"),
        el("button", { class: "btn ghost", onclick: () => player.goId("picker") }, "Find my chapter")),
    ]}));

    add(() => ({ id: "headline", render: () => [
      eyebrow("Together"),
      heroNum(R.commits, "commits"),
      lede(`from <b>${fmt(R.authors)}</b> ${plural(R.authors, "person", "people")}${R.timezones.count > 1 ? ` across <b>${R.timezones.count}</b> time zones` : ""}.`),
      spacer(),
      foot([R.prs && Math.abs(R.prs - R.commits) / R.commits > 0.01 ? `${fmt(R.prs)} pull requests` : null, R.merges ? `${fmt(R.merges)} merges` : null, `${fmt(R.files_touched)} files touched`].filter(Boolean).join(" · ")),
    ]}));

    add(() => {
      const bm = R.by_month, hi = bm.indexOf(Math.max(...bm)), quiet = R.quietest_month;
      return { id: "rhythm", render: () => [
        eyebrow("The rhythm"),
        heroText(MONTHS[hi]),
        lede(`was the busiest month, with <b>${fmt(bm[hi])}</b> commits.${quiet && quiet !== MONTHS[hi] ? ` ${quiet} was the quiet one.` : ""}`),
        monthBars(bm, hi),
        spacer(),
      ]};
    });

    add(() => R.busiest_day && { id: "bigday", render: () => [
      eyebrow("The big day"),
      heroText(longDate(R.busiest_day.date).replace(/^(\w+) /, "$1\n")),
      lede(`<b>${fmt(R.busiest_day.commits)}</b> commits landed in a single day.`),
      spacer(),
      msgs && R.busiest_day.subject ? foot(`Among them: ${q(R.busiest_day.subject)}`, "clamp2") : null,
    ]});

    add(() => R.longest_streak.days > 1 && { id: "streak", render: () => [
      eyebrow("The streak"),
      heroNum(R.longest_streak.days, "days"),
      lede(R.longest_streak.days >= 300 ? `Not one day off. Someone committed every single day from <b>${shortDate(R.longest_streak.start)}</b> to <b>${shortDate(R.longest_streak.end)}</b>.` : `in a row with at least one commit, from <b>${shortDate(R.longest_streak.start)}</b> to <b>${shortDate(R.longest_streak.end)}</b>.`),
      spacer(),
      R.holiday_commits.new_year ? foot(`${fmt(R.holiday_commits.new_year)} ${plural(R.holiday_commits.new_year, "commit")} landed on New Year's Day.${R.holiday_commits.christmas ? ` ${fmt(R.holiday_commits.christmas)} on Christmas Day.` : ""}`) : null,
    ]});

    add(() => {
      const bh = R.by_hour, hi = bh.indexOf(Math.max(...bh));
      const night = R.night_share;
      return { id: "clocks", render: () => [
        eyebrow("Around the clock"),
        night > 0 ? heroNum(Math.round(night * 100), "%") : heroText("No late nights"),
        lede(night > 0 ? `of commits landed between 10pm and 5am, by each author's own clock. Peak hour: <b>${hour12(hi)}</b>.` : `Everything shipped at a civilised hour. Peak hour: <b>${hour12(hi)}</b>, by each author's own clock.`),
        hourBars(bh, hi),
        tiles([[pct(R.weekend_share), "on weekends"], [`${fmt(R.timezones.span_hours)}h`, "time-zone spread"]]),
        spacer(),
      ]};
    });

    add(() => R.words && R.words.length > 3 && { id: "words", render: () => [
      eyebrow("The vocabulary"),
      heroText(`“${R.words[0][0]}”`),
      lede(`showed up in <b>${fmt(R.words[0][1])}</b> commit messages.`),
      cloud(R.words.slice(1)),
      spacer(),
      foot(`By type: ${typeMix(R.types)}${R.reverts ? ` · <b>${fmt(R.reverts)}</b> reverts` : ""}`),
    ]});

    add(() => R.languages.length > 0 && { id: "languages", render: () => [
      eyebrow("The languages"),
      heroText(R.languages[0].name),
      lede(`<b>${pct(R.languages[0].share)}</b> of all changed lines.${R.languages[1] ? ` Then ${R.languages[1].name} at ${pct(R.languages[1].share)}.` : ""}`),
      stackedShares(R.languages),
      spacer(),
      foot(`<b>+${compact(R.lines.added)}</b> lines added, <b>−${compact(R.lines.removed)}</b> removed. Net <b>${R.lines.net >= 0 ? "+" : "−"}${compact(Math.abs(R.lines.net))}</b>.`),
    ]});

    add(() => R.directories && R.directories.length > 1 && { id: "hotspots", render: () => [
      eyebrow("The hotspots"),
      heroText(R.directories[0].name + "/", "mono"),
      lede(`saw <b>${pct(R.directories[0].share)}</b> of the action.`),
      board(R.directories.slice(0, 6), "share", { fmt: d => pct(d.share) }),
      spacer(),
    ]});

    add(() => R.ai_assist && R.ai_assist.commits > 0 && { id: "ai", render: () => [
      eyebrow("The co-pilots"),
      heroNum(Math.round(R.ai_assist.share * 100), "%"),
      lede(`of commits listed an AI assistant as co\u2011author. That's <b>${fmt(R.ai_assist.commits)}</b> commits.`),
      board(R.ai_assist.top, "commits"),
      spacer(),
      R.ai_assist.top.reduce((a, t) => a + t.commits, 0) > R.ai_assist.commits ? foot("Some commits credit more than one assistant.") : null,
    ]});

    add(() => (R.bots.share >= 0.01 || R.bots.commits >= 50) && { id: "robots", render: () => [
      eyebrow("The robots"),
      heroNum(R.bots.commits, "commits"),
      lede(`came from bots. <b>${pct(R.bots.share)}</b> of everything. They never took a weekend.`),
      spacer(),
    ]});

    add(() => R.newcomers && R.newcomers.count > 0 && { id: "newcomers", render: () => [
      eyebrow("New faces"),
      heroNum(R.newcomers.count, plural(R.newcomers.count, "person", "people")),
      lede(`made their very first commit here ${THIS}.`),
      spacer(),
      foot(`Including ${R.newcomers.names.map(esc).join(", ")}.`),
    ]});

    add(() => ({ id: "shoutouts", render: () => {
      const out = [eyebrow("Shoutouts"), heroText("Thank you", "accent")];
      out.push(el("p", { class: "board-title" }, "Most commits"), board(R.top_committers, "commits"));
      if (R.top_reviewers.length) out.push(el("p", { class: "board-title" }, "Most reviews"), board(R.top_reviewers.slice(0, 3), "reviews", { compact: true }));
      if (R.top_coauthor_pairs.length) { const d = R.top_coauthor_pairs[0]; out.push(el("p", { class: "board-title" }, "Duo of the year"), foot(`<b>${esc(d.names[0])}</b> & <b>${esc(d.names[1])}</b> co-authored <b>${fmt(d.commits)}</b> commits.`)); }
      out.push(spacer());
      return out;
    }}));

    add(() => R.tags.length > 0 && { id: "shipped", render: () => [
      eyebrow("Shipped"),
      heroNum(R.tags.length, plural(R.tags.length, "release")),
      lede((() => { const finals = R.tags.filter(t => !/rc|alpha|beta|dev|pre/i.test(t.name)); const T = finals.length ? finals : R.tags;
        return `tagged ${THIS}. First <b>${esc(T[0].name)}</b> in ${MONTHS[parseDate(T[0].date).getMonth()]}, latest <b>${esc(T[T.length - 1].name)}</b>.`; })()),
      el("div", { class: "chips" }, R.tags.slice(-8).map(t => el("span", {}, t.name)), R.tags.length > 8 ? el("span", {}, `+${R.tags.length - 8} more`) : null),
      spacer(),
    ]});

    add(() => ({ id: "picker", theme: "ink", render: () => pickerSlide() }));

    add(() => ({ id: "outro", theme: "noir", render: () => [
      eyebrow("That's a wrap"),
      heroText(`${NAME} ${FULL ? YEAR : ""}`.trim(), "accent"),
      lede(`<b>${fmt(R.commits)}</b> commits, <b>${fmt(R.authors)}</b> ${plural(R.authors, "person", "people")}, ${FULL ? "one year" : PERIOD}. Send this file to the team: everyone can find their own chapter.`),
      spacer(),
      el("div", { class: "btn-row ui" },
        el("button", { class: "btn", onclick: () => player.goId("picker") }, "Find my chapter"),
        el("button", { class: "btn ghost", onclick: () => player.go(0) }, "Replay")),
      foot(`Made with gitstalgia · generated ${META.generated_at}`),
    ]}));
    return S;
  }

  /* ---------- picker ---------- */
  function pickerSlide() {
    const input = el("input", { type: "search", id: "who", placeholder: "Type your name or email…", autocomplete: "off", spellcheck: "false", "aria-label": "Your name" });
    const list = el("ul", { role: "listbox" });
    const hint = el("p", { class: "hint" }, "Most active this year. Start typing to find yourself.");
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
      list.replaceChildren(...shown.map((p, i) => el("li", { role: "option" }, el("button", { class: i === active ? "active" : "", onclick: () => pick(p) }, p.name, el("span", { class: "c" }, `${fmt(p.commits)} ${plural(p.commits, "commit")}`)))));
      hint.textContent = !qv ? "Most active this year. Start typing to find yourself." : shown.length ? `${shown.length === 8 ? "Top 8 of " : ""}${PEOPLE.length} contributors` : qv.includes("@") ? "No match for that email. Try your name as it appears in git." : "Nobody by that name. Try a shorter part of it, or your email.";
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
      eyebrow("Now, your turn"),
      heroText("Who are you?"),
      el("div", { class: "picker ui" }, input, hint, list),
      spacer(),
      el("div", { class: "btn-row ui" }, el("button", { class: "link", onclick: () => player.next() }, "Just browsing →")),
    ];
  }

  /* ---------- personal deck ---------- */
  function personSlides(p) {
    const S = [], msgs = META.show_messages, first = firstName(p.name), many = PEOPLE.length >= 10;
    const add = fn => { const s = fn(); if (s) S.push(s); };
    const cameo = p.commits <= 2;

    add(() => ({ id: "hello", theme: "plum", render: () => [
      eyebrow(brand(), ` · ${PERIOD}`),
      heroText(`Hi, ${first}.`),
      lede(cameo ? `You dropped by ${THIS}. Let's see what you left behind.` : `This is your ${FULL ? "year" : "stretch"} in ${esc(NAME)}, one slide at a time.`),
      spacer(),
      foot(`Not you? <button class="link" id="switch">Pick someone else</button>`),
    ]}));

    add(() => ({ id: "number", render: () => [
      eyebrow("Your commits"),
      heroNum(p.commits, plural(p.commits, "commit")),
      lede(cameo ? `One of <b>${fmt(PEOPLE.length)}</b> people who shipped something here ${THIS}.`
         : many ? `That puts you in the <b>top ${p.percentile}%</b> of ${fmt(PEOPLE.length)} contributors${p.rank <= 3 ? `, <b>#${p.rank}</b> overall` : ""}.`
         : `<b>${pct(p.share)}</b> of everything that landed this year.`),
      p.commits >= 3 ? monthBars(p.by_month, p.by_month.indexOf(Math.max(...p.by_month))) : null,
      spacer(),
      many && p.commits >= 3 ? foot(`${pct(p.share)} of all commits · ${fmt(p.prs)} pull requests`) : null,
    ]}));

    add(() => ({ id: "footprint", render: () => [
      eyebrow("Your footprint"),
      heroNum(p.lines.added + p.lines.removed, "lines", { compact: true }),
      lede(`<b>+${fmt(p.lines.added)}</b> added, <b>−${fmt(p.lines.removed)}</b> removed, across <b>${fmt(p.files)}</b> ${plural(p.files, "file")}.`),
      p.biggest_commit ? ref("Biggest commit", p.biggest_commit, msgs) : null,
      p.biggest_commit ? foot(`${fmt(p.biggest_commit.lines)} lines in one go.`) : null,
      spacer(),
    ]}));

    add(() => !cameo && { id: "glance", render: () => [
      eyebrow(FULL ? "Your year at a glance" : "At a glance"),
      heroNum(p.active_days, plural(p.active_days, "day")),
      lede(`with at least one commit. Your busiest: <b>${shortDate(p.busiest_day.date)}</b>, ${fmt(p.busiest_day.commits)} ${plural(p.busiest_day.commits, "commit")}.`),
      heatmap(p.by_day, p.busiest_day && p.busiest_day.date),
      spacer(),
    ]});

    add(() => ({ id: "rhythm", render: () => [
      eyebrow("Your rhythm"),
      heroText(p.time_persona.title),
      lede(p.time_persona.blurb),
      p.commits >= 3 ? hourBars(p.by_hour, p.favorite_hour) : null,
      spacer(),
      foot(`Favourite day: <b>${DAYS[p.favorite_weekday]}</b> · favourite hour: <b>${hour12(p.favorite_hour)}</b>`),
    ]}));

    add(() => !cameo && p.longest_streak.days >= 2 && { id: "streak", render: () => [
      eyebrow("Your longest streak"),
      heroNum(p.longest_streak.days, "days"),
      lede(`in a row, <b>${shortDate(p.longest_streak.start)}</b> to <b>${shortDate(p.longest_streak.end)}</b>.${p.longest_streak.days >= 14 ? " Did you sleep?" : ""}`),
      spacer(),
    ]});

    add(() => p.languages.length > 0 && { id: "languages", render: () => [
      eyebrow("Your languages"),
      heroText(p.languages[0].name),
      lede(`<b>${pct(p.languages[0].share)}</b> of your changes.${p.languages.length > 2 ? ` ${p.languages.length - 1} other ${plural(p.languages.length - 1, "language")} too.` : ""}`),
      stackedShares(p.languages),
      p.directories && p.directories.length ? foot(`Mostly in <b>${p.directories.slice(0, 3).map(d => esc(d.name) + "/").join("</b>, <b>")}</b>.`) : null,
      spacer(),
    ]});

    add(() => {
      const words = (p.top_words || []).slice();
      const repoTop = REPO.words && REPO.words[0] ? REPO.words[0][0] : null;
      if (words.length > 1 && words[0][0] === repoTop) words.push(words.shift()); // everyone says "fix"; lead with what is yours
      if (!words.length && !Object.values(p.types).some(Boolean)) return null;
      return { id: "words", render: () => [
        eyebrow("Your vocabulary"),
        words.length ? heroText(`“${words[0][0]}”`) : heroText("Your mix"),
        lede(words.length ? `is your word. It appeared in <b>${fmt(words[0][1])}</b> of your commit messages.` : `Here's how your commits break down.`),
        words.length > 1 ? cloud(words.slice(1)) : null,
        spacer(),
        foot(`By type: ${typeMix(p.types) || "no conventional prefixes. Free spirit."}`),
      ]};
    });

    add(() => (p.coauthors.length || p.ai_assisted || p.reviews_given) && { id: "people", render: () => {
      const out = [eyebrow("Your people")];
      if (p.coauthors.length) {
        out.push(heroText(firstName(p.coauthors[0].name)), lede(`co-authored <b>${fmt(p.coauthors[0].commits)}</b> ${plural(p.coauthors[0].commits, "commit")} with you${p.coauthors.length > 1 ? `. ${p.coauthors.slice(1).map(c => `<b>${esc(firstName(c.name))}</b>`).join(" and ")} ${p.coauthors.length > 2 ? "were" : "was"} in there too` : ""}.`));
      } else if (p.reviews_given) {
        out.push(heroNum(p.reviews_given, "reviews"), lede(`You signed off on other people's work <b>${fmt(p.reviews_given)}</b> ${plural(p.reviews_given, "time")}. Someone has to read all this.`));
      } else {
        out.push(heroNum(p.ai_assisted, plural(p.ai_assisted, "commit")), lede(`of yours listed an AI assistant as co\u2011author. <b>${pct(p.ai_assisted / p.commits)}</b> of your year.`));
      }
      out.push(spacer());
      const bits = [];
      if (p.coauthors.length && p.reviews_given) bits.push(`You reviewed <b>${fmt(p.reviews_given)}</b> changes.`);
      if (p.coauthors.length && p.ai_assisted) bits.push(`<b>${fmt(p.ai_assisted)}</b> of your commits (${pct(p.ai_assisted / p.commits)}) had an AI co-pilot.`);
      if (bits.length) out.push(foot(bits.join(" ")));
      return out;
    }});

    add(() => p.first_commit && { id: "firsts", render: () => [
      eyebrow("Firsts and lasts"),
      heroText(p.is_newcomer ? "Welcome aboard" : "Bookends"),
      p.is_newcomer ? el("div", {}, el("span", { class: "badge" }, "New here")) : lede(`Your ${PERIOD} in two commits.`),
      ref("First commit", p.first_commit, msgs),
      p.last_commit && p.last_commit.date !== p.first_commit.date ? ref("Latest commit", p.last_commit, msgs) : null,
      spacer(),
    ]});

    add(() => ({ id: "archetype", theme: "noir", cls: "reveal pending",
      onEnter: node => setTimeout(() => node.classList.remove("pending"), REDUCED ? 0 : 700),
      render: () => [
        eyebrow("Your archetype"),
        el("div", { class: "mask", "aria-hidden": "true" }, "?"),
        heroText(p.archetype.title, "accent"),
        lede(p.archetype.blurb),
        spacer(),
      ]}));

    add(() => ({ id: "share", theme: "ink", render: () => shareSlide(p) }));
    return S;
  }

  /* ---------- share card ---------- */
  function shareStats(p) {
    return [
      [fmt(p.commits), plural(p.commits, "commit")],
      [compact(p.lines.added + p.lines.removed), "lines changed"],
      [fmt(p.active_days), "active days"],
      [p.longest_streak.days + "d", "longest streak"],
      [p.languages[0] ? p.languages[0].name : "—", "top language"],
      [p.time_persona.title, "rhythm"],
    ];
  }
  function shareText(p) {
    return `My ${PERIOD} in ${NAME}: ${fmt(p.commits)} ${plural(p.commits, "commit")}, ${compact(p.lines.added + p.lines.removed)} lines, ${fmt(p.active_days)} active days. ${p.archetype.title} · ${p.time_persona.title}. #gitstalgia`;
  }
  function shareSlide(p) {
    const card = el("div", { class: "share", id: "sharecard" },
      el("p", { class: "eyebrow" }, el("span", { class: "brand-name" }, NAME), ` · ${PERIOD}`),
      el("div", { class: "name" }, p.name),
      el("div", { class: "arch" }, p.archetype.title),
      el("div", { class: "blurb" }, p.archetype.blurb),
      el("div", { class: "grid" }, shareStats(p).map(([v, k]) => el("div", {}, el("div", { class: "v" }, v), el("div", { class: "k" }, k)))),
      el("div", { class: "brand" }, "made with gitstalgia"));
    const copyBtn = el("button", { class: "btn small", onclick: () => copy(shareText(p), "Copied your summary") }, "Copy text");
    const linkBtn = el("button", { class: "btn small ghost", onclick: () => copy(location.href.replace(/&s=\d+$/, ""), "Link copied") }, "Copy link");
    const pngBtn = el("button", { class: "btn small ghost", onclick: () => downloadPng(p) }, "Download image");
    return [
      eyebrow("Your card"),
      card,
      el("div", { class: "btn-row ui" }, copyBtn, pngBtn, linkBtn),
      spacer(),
      el("div", { class: "btn-row ui" },
        el("button", { class: "btn ghost small", onclick: () => { location.hash = "#repo&s=1"; } }, `${NAME}'s year ▸`),
        el("button", { class: "btn ghost small", onclick: () => { location.hash = "#pick"; } }, "Someone else?")),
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

  function renderShareCanvas(p) {
    const W = 1080, H = 1350, c = document.createElement("canvas"); c.width = W; c.height = H;
    const ctx = c.getContext("2d");
    const cs = getComputedStyle(document.documentElement);
    const grad = ctx.createLinearGradient(0, 0, W, H); grad.addColorStop(0, "#5a2fd0"); grad.addColorStop(1, "#1f6bff");
    ctx.fillStyle = grad; ctx.fillRect(0, 0, W, H);
    const glow = ctx.createRadialGradient(W, H, 0, W, H, 900); glow.addColorStop(0, "rgba(255,209,102,.32)"); glow.addColorStop(1, "rgba(255,209,102,0)");
    ctx.fillStyle = glow; ctx.fillRect(0, 0, W, H);
    const family = (cs.getPropertyValue("--font") || "system-ui, sans-serif").trim();
    const font = (w, s) => `${w} ${s}px ${family}`;
    const wrap = (text, maxW, size, weight) => { ctx.font = font(weight, size); const words = String(text).split(" "), lines = []; let cur = "";
      for (const w of words) { const t = cur ? cur + " " + w : w; if (ctx.measureText(t).width > maxW && cur) { lines.push(cur); cur = w; } else cur = t; }
      if (cur) lines.push(cur); return lines; };
    const pad = 84; let y = 150;
    ctx.fillStyle = "rgba(246,243,255,.75)"; ctx.font = font(800, 30); ctx.letterSpacing = "5px";
    ctx.fillText(`${NAME} · ${PERIOD}`.toUpperCase(), pad, y); ctx.letterSpacing = "0px";
    y += 110; ctx.fillStyle = "#f6f3ff";
    const nameLines = wrap(p.name, W - pad * 2, 104, 800); ctx.font = font(800, 104);
    for (const ln of nameLines) { ctx.fillText(ln, pad, y); y += 108; }
    y += 30; ctx.fillStyle = "#ffd166";
    const archLines = wrap(p.archetype.title, W - pad * 2, 84, 800); ctx.font = font(800, 84);
    for (const ln of archLines) { ctx.fillText(ln, pad, y); y += 90; }
    y += 6; ctx.fillStyle = "rgba(246,243,255,.86)"; ctx.font = font(600, 32);
    for (const ln of wrap(p.archetype.blurb, W - pad * 2, 32, 600)) { ctx.fillText(ln, pad, y); y += 42; }
    const stats = shareStats(p), colW = (W - pad * 2) / 2;
    const rows = Math.ceil(stats.length / 2), top = Math.max(y + 90, 640), bottom = H - 190;
    const rowGap = (bottom - top) / Math.max(rows - 1, 1);
    stats.forEach(([v, k], i) => {
      const x = pad + (i % 2) * colW, yy = top + Math.floor(i / 2) * rowGap;
      ctx.fillStyle = "#f6f3ff"; ctx.font = font(800, 72); ctx.fillText(String(v), x, yy);
      ctx.fillStyle = "rgba(246,243,255,.85)"; ctx.font = font(800, 24); ctx.letterSpacing = "3px"; ctx.fillText(k.toUpperCase(), x, yy + 42); ctx.letterSpacing = "0px";
    });
    ctx.fillStyle = "rgba(246,243,255,.7)"; ctx.font = font(800, 24); ctx.letterSpacing = "4px";
    ctx.fillText("MADE WITH GITSTALGIA", pad, H - 90); ctx.letterSpacing = "0px";
    return c;
  }
  function downloadPng(p) {
    renderShareCanvas(p).toBlob(blob => {
      if (!blob) { toast("Couldn't render the image"); return; }
      const a = el("a", { href: URL.createObjectURL(blob), download: `${NAME}-${FULL ? YEAR : RANGE.start + "-" + RANGE.end}-${p.name}.png`.replace(/[^\w.\-]+/g, "-") });
      document.body.append(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 2000);
      toast("Image downloaded");
    }, "image/png");
  }

  /* ---------- player ---------- */
  class Player {
    constructor() {
      this.stage = document.querySelector(".stage");
      this.progress = document.querySelector(".progress");
      this.card = document.querySelector(".card");
      this.announcer = document.getElementById("announcer");
      this.menu = document.querySelector(".menu");
      this.deck = []; this.i = -1; this.mode = "repo"; this.person = null;
      const INTERACTIVE = "button, a, input, textarea, select, label, .ui, .menu, .topbar, .picker";
      document.addEventListener("keydown", e => {
        if (e.target.matches("input, textarea")) return;
        const onControl = e.target.matches("button, a");
        if (e.key === "ArrowRight" || (e.key === " " || e.key === "Enter") && !onControl) { this.next(); e.preventDefault(); }
        else if (e.key === "ArrowLeft") { this.prev(); e.preventDefault(); }
        else if (e.key === "Escape") this.toggleMenu(false);
      });
      // Tap/click anywhere on the card: right two thirds forward, left third back. Controls are exempt.
      let sx = 0, sy = 0, st = 0, swiped = false, onCtl = false;
      this.card.addEventListener("pointerdown", e => { sx = e.clientX; sy = e.clientY; st = Date.now(); swiped = false; onCtl = !!e.target.closest(INTERACTIVE); }, { passive: true });
      this.card.addEventListener("pointerup", e => {
        if (onCtl) return;
        const dx = e.clientX - sx, dy = e.clientY - sy;
        if (Math.abs(dx) > 48 && Math.abs(dx) > Math.abs(dy) * 1.5 && Date.now() - st < 700) { swiped = true; dx < 0 ? this.next() : this.prev(); }
      }, { passive: true });
      this.card.addEventListener("click", e => {
        if (swiped) { swiped = false; return; }
        if (e.target.closest(INTERACTIVE)) return;
        const r = this.card.getBoundingClientRect();
        (e.clientX - r.left) / r.width < 0.34 ? this.prev() : this.next();
      });
      document.querySelector(".chip-menu").addEventListener("click", e => { e.stopPropagation(); this.toggleMenu(); });
      document.addEventListener("click", e => { if (!this.menu.contains(e.target)) this.toggleMenu(false); });
      const prevA = el("button", { class: "arrow prev", "aria-label": "Previous", onclick: () => this.prev() }, "←");
      const nextA = el("button", { class: "arrow next", "aria-label": "Next", onclick: () => this.next() }, "→");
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
        toast("Couldn't find that person. Pick again.");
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
      this.deck.forEach((s, i) => { if (!s.theme) s.theme = THEMES[(i + offset) % THEMES.length]; });
      this.progress.replaceChildren(...this.deck.map(() => el("span", { class: "seg" }, el("i"))));
      this.stage.replaceChildren();
    }
    goId(id, silent) { const i = this.deck.findIndex(s => s.id === id); if (i >= 0) this.go(i, silent); }
    next() { if (this.i < this.deck.length - 1) this.go(this.i + 1); }
    prev() { if (this.i > 0) this.go(this.i - 1); }
    go(i, silent) {
      i = Math.max(0, Math.min(this.deck.length - 1, i));
      if (i === this.i) return;
      const dir = i > this.i ? 1 : -1; this.i = i;
      const slide = this.deck[i];
      this.card.dataset.theme = slide.theme; document.documentElement.dataset.theme = slide.theme;
      for (const old of [...this.stage.children]) {
        if (REDUCED || old.classList.contains("leave")) { old.remove(); continue; }
        old.classList.add("leave");
        setTimeout(() => old.remove(), 300);
      }
      const node = el("section", { class: "slide enter " + ["deco-a", "deco-b", "deco-c"][i % 3] + (slide.cls ? " " + slide.cls : ""), role: "group", "aria-roledescription": "slide", "aria-label": `Slide ${i + 1} of ${this.deck.length}` });
      const kids = slide.render().filter(Boolean);
      if (!kids.some(k => k.classList && k.classList.contains("spacer"))) kids.push(spacer());
      node.append(el("div", { class: "spacer top" }), ...kids);
      this.stage.append(node);
      node.querySelectorAll("[class~=hero]").forEach(h => h._count && h._count());
      if (slide.onEnter) slide.onEnter(node);
      const sw = node.querySelector("#switch"); if (sw) sw.addEventListener("click", () => { location.hash = "#pick"; });
      [...this.progress.children].forEach((seg, k) => { seg.classList.toggle("done", k < i); seg.classList.toggle("now", k === i); });
      const eb = node.querySelector(".eyebrow"), hero = node.querySelector(".hero");
      this.announcer.textContent = `${eb ? eb.textContent + ". " : ""}${hero ? hero.textContent : ""}`;
      if (!silent || location.hash === "") this.syncHash();
      if (this.mode === "repo" && slide.id === "picker" && matchMedia("(pointer:fine)").matches) setTimeout(() => node.querySelector("input")?.focus(), 350);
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
        el("button", { onclick: () => { location.hash = "#repo&s=1"; } }, "The repo's year"),
        el("button", { onclick: () => { location.hash = "#pick"; } }, this.person ? "Switch person" : "Find my chapter"),
        this.person ? el("button", { onclick: () => { location.hash = `#me=${encodeURIComponent(this.person.name)}&s=0`; } }, `Replay ${firstName(this.person.name)}'s chapter`) : null,
        el("hr"),
        el("button", { onclick: () => copy(location.href, "Link copied") }, "Copy link to this slide"),
        el("button", { onclick: () => this.go(0) }, "Start over"),
        el("div", { class: "meta" }, `${fmt(REPO.commits)} commits · ${fmt(PEOPLE.length)} people · gitstalgia ${META.tool_version}`));
      this.menu.hidden = false;
    }
  }
  const player = new Player();
  window.gitstalgia = { player, data: DATA, fnv1a32, renderShareCanvas };
})();
