/* Terminal theme hooks: ASCII charts and a screen-dump share card. */
window.gitstalgiaTheme = (() => {
  const BLOCKS = "▁▂▃▄▅▆▇█", SHADES = "·░▒▓█";

  function bars(values, labels, hi, opts, ctx) {
    const { el, fmt } = ctx, max = Math.max(1, ...values);
    const row = el("div", { class: "ascii", role: "img", "aria-label": opts.label || "", style: `--cols:${values.length}` });
    values.forEach((v, i) => {
      const ch = v ? BLOCKS[Math.min(7, Math.round((v / max) * 7))] : "\u00a0";
      row.append(el("span", { class: "col" + (i === hi ? " hi" : ""), title: `${labels[i] || i}: ${fmt(v)}` }, el("b", {}, ch), el("i", {}, labels[i] ? String(labels[i]) : "")));
    });
    return el("div", { class: "viz" }, row, el("p", { class: "foot" }, `max ${fmt(max)}`));
  }

  function heatmap(byDay, peakDate, ctx) {
    const { el, parseDate, RANGE, plural } = ctx;
    const start = parseDate(RANGE.start), end = parseDate(RANGE.end), startCol = (start.getDay() + 6) % 7;
    const vals = Object.values(byDay), max = Math.max(1, ...vals);
    const rows = Array.from({ length: 7 }, () => []);
    for (let i = 0; i < startCol; i++) rows[i].push(null);
    let col = 0;
    for (let d = new Date(start); d <= end; d.setDate(d.getDate() + 1)) {
      const key = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
      const v = byDay[key] || 0, row = (d.getDay() + 6) % 7;
      rows[row].push({ key, v });
      if (row === 6) col++;
    }
    const pre = el("pre", { class: "ascii-heat", role: "img", "aria-label": "Commits per day" });
    rows.forEach((cells, r) => {
      cells.forEach(c => {
        if (!c) { pre.append(" "); return; }
        const ch = !c.v ? SHADES[0] : SHADES[Math.min(4, 1 + Math.floor((c.v / max) * 3.999))];
        pre.append(el("span", { class: c.key === peakDate ? "peak" : "", title: `${c.key}: ${c.v} ${plural(c.v, "commit")}` }, ch));
      });
      if (r < 6) pre.append("\n");
    });
    return el("div", { class: "viz" }, pre);
  }

  function shareCard(p, ctx) {
    const { el, esc, archetypeOf, personaOf, shareStats, Vt } = ctx;
    const arch = archetypeOf(p), rows = shareStats(p).map(([v, k]) => `<span class="k">${esc(k).padEnd(16, " ")}</span> <span class="v">${esc(v)}</span>`).join("\n");
    const line = "─".repeat(34);
    return el("div", { class: "share term", id: "sharecard" },
      el("pre", { html: `<span class="k">$ cat ~/.profile</span>\n┌${line}┐\n<span class="v">${esc(p.name)}</span>\n<span class="k">${esc(ctx.NAME)} · ${esc(ctx.PERIOD)}</span>\n\n<span class="v">${esc(arch.title)}</span>\n${esc(ctx.strip(arch.blurb))}\n\n${rows}\n└${line}┘\n<span class="k"># ${esc(Vt("share.brand"))}</span>` }));
  }

  function shareCanvas(p, ctx) {
    const { archetypeOf, shareStats, wrapText, cssVar, strip } = ctx;
    const W = 1080, H = 1350, c = document.createElement("canvas"); c.width = W; c.height = H;
    const x = c.getContext("2d"), fg = "#39ff88", bright = "#d6ffcc", dim = "rgba(57,255,136,.6)";
    const mono = cssVar("--mono", "Menlo, monospace");
    x.fillStyle = "#04110a"; x.fillRect(0, 0, W, H);
    for (let y = 0; y < H; y += 4) { x.fillStyle = "rgba(0,0,0,.25)"; x.fillRect(0, y, W, 1); }
    x.shadowColor = "rgba(57,255,136,.6)"; x.shadowBlur = 12;
    x.strokeStyle = fg; x.lineWidth = 3; x.strokeRect(50, 50, W - 100, H - 100);
    const line = (text, y, color = fg, size = 34, weight = 600) => { x.fillStyle = color; x.font = `${weight} ${size}px ${mono}`; x.fillText(text, 96, y); };
    let y = 150;
    line(`$ cat ~/.profile`, y, dim, 30); y += 70;
    line(`# ${ctx.NAME} · ${ctx.PERIOD}`, y, dim, 30); y += 90;
    for (const ln of wrapText(x, p.name, W - 192, 72, 700, mono).slice(0, 2)) { line(ln, y, bright, 72, 700); y += 84; }
    y += 20;
    const arch = archetypeOf(p);
    line(`ARCHETYPE=${strip(arch.title)}`, y, fg, 40, 700); y += 56;
    for (const ln of wrapText(x, strip(arch.blurb), W - 192, 30, 500, mono)) { line(`# ${ln}`, y, dim, 30, 500); y += 42; }
    y += 40;
    for (const [v, k] of shareStats(p)) { line(`${k.toUpperCase().replace(/\s+/g, "_").padEnd(16, " ")}= ${v}`, y, fg, 34); y += 54; }
    line(`$ ▮`, y + 30, fg, 34);
    line(`# ${ctx.Vt("share.brand")}`, H - 96, dim, 26);
    return c;
  }
  return { bars, heatmap, shareCard, shareCanvas };
})();
