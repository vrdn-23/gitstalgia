/* Arcade theme hooks: numbers drawn as 5×7 pixel glyphs, a hi-score share card and its PNG. */
window.gitstalgiaTheme = (() => {
  const GLYPHS = {
    "0": ["01110","10001","10011","10101","11001","10001","01110"],
    "1": ["00100","01100","00100","00100","00100","00100","01110"],
    "2": ["01110","10001","00001","00010","00100","01000","11111"],
    "3": ["11111","00010","00100","00010","00001","10001","01110"],
    "4": ["00010","00110","01010","10010","11111","00010","00010"],
    "5": ["11111","10000","11110","00001","00001","10001","01110"],
    "6": ["00110","01000","10000","11110","10001","10001","01110"],
    "7": ["11111","00001","00010","00100","01000","01000","01000"],
    "8": ["01110","10001","10001","01110","10001","10001","01110"],
    "9": ["01110","10001","10001","01111","00001","00010","01100"],
    ",": ["00000","00000","00000","00000","00110","00100","01000"],
    ".": ["00000","00000","00000","00000","00000","01100","01100"],
    "%": ["11001","11010","00010","00100","01000","01011","10011"],
  };
  const pixelable = text => [...text].every(ch => GLYPHS[ch]);
  const ordinal = n => { const m = n % 100; return n + (m >= 11 && m <= 13 ? "TH" : ["TH", "ST", "ND", "RD"][n % 10] || "TH"); };

  function heroNum(n, unit, opts, ctx, fallback) {
    const { el, fmt, compact, REDUCED } = ctx;
    const text = opts.compact ? compact(n) : fmt(n);
    if (!pixelable(text)) return fallback(n, unit, opts);
    const digits = text.length, px = Math.max(5, Math.min(14, Math.floor(60 / digits))); // fits ~7 glyphs in a 430px card
    const h = el("h1", { class: "hero pix" + (opts.accent ? " accent" : ""), style: `--px:min(${px}px, ${(100 / (digits * 7.6)).toFixed(2)}cqw)`, "aria-label": `${text}${unit ? " " + unit : ""}` });
    const draw = t => {
      h.querySelectorAll(".g").forEach(g => g.remove());
      const glyphs = [...t].map(ch => { const g = el("span", { class: "g", "aria-hidden": "true" }); GLYPHS[ch].forEach(row => [...row].forEach(b => g.append(el("i", { class: b === "1" ? "on" : "" })))); return g; });
      h.prepend(...glyphs);
    };
    draw(REDUCED ? text : "0");
    if (unit) h.append(el("span", { class: "unit" + (unit.length <= 2 ? " inline" : "") }, unit));
    h._count = () => {
      if (REDUCED) return;
      const t0 = performance.now(), D = 900;
      const step = now => {
        const p = Math.min(1, (now - t0) / D), e = 1 - Math.pow(1 - p, 3);
        const t = p < 1 ? (opts.compact ? compact(n * e) : fmt(n * e)) : text;
        if (pixelable(t)) draw(t);
        if (p < 1) requestAnimationFrame(step);
      };
      requestAnimationFrame(step);
    };
    return h;
  }

  function shareCard(p, ctx) {
    const { el, fmt, Vt, archetypeOf, shareStats } = ctx, arch = archetypeOf(p);
    return el("div", { class: "share hiscore", id: "sharecard" },
      el("div", { class: "ttl" }, "HI-SCORE"),
      el("div", { class: "sub" }, `${ctx.NAME} · ${ctx.PERIOD}`),
      el("div", { class: "row1" }, el("span", { class: "rk" }, ordinal(p.rank || 1)), el("span", { class: "nm" }, p.name), el("span", { class: "sc" }, fmt(p.commits))),
      el("div", { class: "cls" }, `CLASS: ${arch.title}`),
      el("div", { class: "blurb", html: arch.blurb }),
      el("table", {}, shareStats(p).slice(1).map(([v, k]) => el("tr", {}, el("td", {}, k), el("td", {}, v)))),
      el("div", { class: "brand" }, `${Vt("share.brand")} · insert coin`));
  }

  function shareCanvas(p, ctx) {
    const { fmt, archetypeOf, shareStats, wrapText, cssVar, strip } = ctx;
    const W = 1080, H = 1350, c = document.createElement("canvas"); c.width = W; c.height = H;
    const x = c.getContext("2d"), mono = cssVar("--mono", "Menlo, monospace");
    const g = x.createLinearGradient(0, 0, 0, H); g.addColorStop(0, "#0a0a1a"); g.addColorStop(1, "#1a0b3b");
    x.fillStyle = g; x.fillRect(0, 0, W, H);
    for (let y = 0; y < H; y += 6) { x.fillStyle = "rgba(0,0,0,.25)"; x.fillRect(0, y, W, 2); }
    x.strokeStyle = "#ffe600"; x.lineWidth = 10; x.strokeRect(45, 45, W - 90, H - 90);
    const text = (t, X, Y, size, color, weight = 800, align = "left") => { x.fillStyle = color; x.font = `${weight} ${size}px ${mono}`; x.textAlign = align; x.fillText(t, X, Y); };
    x.shadowColor = "#ff2d95"; x.shadowOffsetX = 8; x.shadowOffsetY = 8;
    text("HI-SCORE", W / 2, 200, 110, "#ffe600", 800, "center");
    x.shadowColor = "transparent";
    text(`${ctx.NAME} · ${ctx.PERIOD}`.toUpperCase(), W / 2, 260, 28, "rgba(248,248,255,.7)", 700, "center");
    // pixel digits of the score
    const score = fmt(p.commits), px = Math.min(22, Math.floor(700 / (score.length * 6)));
    const total = score.length * 6 * px - px; let sx = (W - total) / 2;
    for (const ch of score) { const rows = GLYPHS[ch] || GLYPHS["0"]; rows.forEach((row, r) => [...row].forEach((b, col) => { if (b === "1") { x.fillStyle = "#f8f8ff"; x.fillRect(sx + col * px, 330 + r * px, px - 2, px - 2); } })); sx += 6 * px; }
    text(`${ordinal(p.rank || 1)}   ${p.name.toUpperCase()}`, 110, 560, 40, "#12d6ff");
    const arch = archetypeOf(p);
    text(`CLASS: ${strip(arch.title).toUpperCase()}`, 110, 640, 44, "#ff2d95");
    let y = 700; x.textAlign = "left";
    for (const ln of wrapText(x, strip(arch.blurb), W - 220, 28, 600, mono)) { text(ln, 110, y, 28, "rgba(248,248,255,.85)", 600); y += 40; }
    y += 40;
    for (const [v, k] of shareStats(p).slice(1)) { text(k.toUpperCase(), 110, y, 30, "#f8f8ff", 700); text(String(v).toUpperCase(), W - 110, y, 30, "#ffe600", 800, "right"); x.fillStyle = "rgba(248,248,255,.2)"; x.fillRect(110, y + 18, W - 220, 3); y += 70; }
    text("INSERT COIN", W / 2, H - 120, 36, "#ffe600", 800, "center");
    text(ctx.Vt("share.brand").toUpperCase(), W / 2, H - 80, 22, "rgba(248,248,255,.6)", 700, "center");
    return c;
  }
  return { heroNum, shareCard, shareCanvas };
})();
