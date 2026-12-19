/* Mission Control hooks: a launch countdown on the cover, a live mission clock, GO flags on the poll board,
   a circular mission patch as the share card and its PNG. */
window.gitstalgiaTheme = (() => {
  const initials = name => name.trim().split(/\s+/).slice(0, 2).map(w => w[0] || "").join("").toUpperCase() || "?";
  const pad2 = n => String(n).padStart(2, "0");

  function missionClock(ctx) {
    if (document.querySelector(".met")) return;
    const t0 = Date.now(), met = ctx.el("div", { class: "met ui", "aria-hidden": "true" }, "MET T+ 00:00:00");
    document.querySelector(".card").append(met);
    if (ctx.REDUCED) return;
    setInterval(() => { const s = Math.floor((Date.now() - t0) / 1000); met.textContent = `MET T+ ${pad2(Math.floor(s / 3600))}:${pad2(Math.floor(s / 60) % 60)}:${pad2(s % 60)}`; }, 1000);
  }

  function countdown(node, ctx) {
    const hero = node.querySelector(".hero"); if (!hero) return;
    const clock = ctx.el("div", { class: "countdown", "aria-hidden": "true" }, ctx.el("span", { class: "t" }, "T-"), ctx.el("span", { class: "n" }, "10"));
    hero.before(clock);
    if (ctx.REDUCED) { clock.remove(); return; }
    hero.classList.add("prelaunch"); let n = 10;
    const tick = setInterval(() => {
      n -= 1;
      if (n > 0) { clock.querySelector(".n").textContent = String(n); return; }
      clearInterval(tick);
      clock.querySelector(".t").textContent = ""; clock.querySelector(".n").textContent = "LIFTOFF"; clock.classList.add("go");
      setTimeout(() => { clock.remove(); hero.classList.remove("prelaunch"); }, 700);
    }, 160);
  }

  function decorate(node, slide, i, ctx) {
    missionClock(ctx);
    if (slide.id === "cover") countdown(node, ctx);
    if (slide.id === "shoutouts") node.querySelectorAll(".board li").forEach(li => li.append(ctx.el("span", { class: "go" }, "GO")));
    if (["headline", "number", "footprint", "glance"].includes(slide.id)) node.append(ctx.el("div", { class: "ticks", "aria-hidden": "true" }));
  }

  function ringText(svg, text, r, id) {
    const ns = "http://www.w3.org/2000/svg", S = (t, a) => { const e = document.createElementNS(ns, t); for (const [k, v] of Object.entries(a)) e.setAttribute(k, v); return e; };
    const defs = S("defs", {}), path = S("path", { id, d: `M 50 ${50 + r} A ${r} ${r} 0 1 1 50.01 ${50 + r}`, fill: "none" });
    defs.append(path); svg.append(defs);
    const t = S("text", { class: "ring", "font-size": "6.2", "letter-spacing": "1.1" }), tp = S("textPath", { href: "#" + id, startOffset: "50%", "text-anchor": "middle" });
    tp.textContent = text; t.append(tp); svg.append(t);
  }
  function shareCard(p, ctx) {
    const { el, Vt, archetypeOf, personaOf, shareStats } = ctx, arch = archetypeOf(p);
    const ns = "http://www.w3.org/2000/svg", svg = document.createElementNS(ns, "svg"); svg.setAttribute("viewBox", "0 0 100 100"); svg.setAttribute("class", "mpatch");
    const S = (t, a) => { const e = document.createElementNS(ns, t); for (const [k, v] of Object.entries(a)) e.setAttribute(k, v); return e; };
    svg.append(S("circle", { cx: 50, cy: 50, r: 48, class: "outer" }), S("circle", { cx: 50, cy: 50, r: 40, class: "inner" }));
    for (let k = 0; k < 24; k++) { const a = k / 24 * Math.PI * 2; svg.append(S("line", { x1: 50 + Math.cos(a) * 41, y1: 50 + Math.sin(a) * 41, x2: 50 + Math.cos(a) * 43, y2: 50 + Math.sin(a) * 43, class: "tick" })); }
    ringText(svg, `${ctx.NAME.toUpperCase()} · MISSION ${ctx.PERIOD} · `, 44, "ring-" + Math.random().toString(36).slice(2, 7));
    const big = S("text", { x: 50, y: 56, "text-anchor": "middle", class: "init" }); big.textContent = initials(p.name); svg.append(big);
    return el("div", { class: "share patch", id: "sharecard" },
      svg,
      el("div", { class: "arch" }, arch.title),
      el("div", { class: "name" }, p.name),
      el("div", { class: "blurb", html: arch.blurb }),
      el("div", { class: "rows" }, shareStats(p).map(([v, k]) => el("div", {}, el("span", { class: "k" }, k), el("span", { class: "v" }, v)))),
      el("div", { class: "brand" }, `${Vt("share.brand")} · ${personaOf(p).title}`));
  }

  function shareCanvas(p, ctx) {
    const { archetypeOf, shareStats, wrapText, cssVar, strip } = ctx;
    const W = 1080, H = 1350, c = document.createElement("canvas"); c.width = W; c.height = H;
    const x = c.getContext("2d"), mono = cssVar("--mono", "Menlo, monospace"), sans = cssVar("--font", "Helvetica, Arial, sans-serif"), amber = "#ffb347", fg = "#e8f1ff";
    x.fillStyle = "#070e1a"; x.fillRect(0, 0, W, H);
    let seed = 11; x.fillStyle = "rgba(232,241,255,.5)";
    for (let i = 0; i < 160; i++) { seed = (seed * 16807) % 2147483647; const px = seed % W; seed = (seed * 16807) % 2147483647; const py = seed % H; x.fillRect(px, py, 2, 2); }
    // grid
    x.strokeStyle = "rgba(232,241,255,.06)"; x.lineWidth = 1;
    for (let gx = 0; gx < W; gx += 48) { x.beginPath(); x.moveTo(gx, 0); x.lineTo(gx, H); x.stroke(); }
    for (let gy = 0; gy < H; gy += 48) { x.beginPath(); x.moveTo(0, gy); x.lineTo(W, gy); x.stroke(); }
    // patch
    const cx = W / 2, cy = 430, R = 300;
    x.fillStyle = "#0b1526"; x.beginPath(); x.arc(cx, cy, R, 0, Math.PI * 2); x.fill();
    x.strokeStyle = amber; x.lineWidth = 10; x.beginPath(); x.arc(cx, cy, R - 6, 0, Math.PI * 2); x.stroke();
    x.lineWidth = 3; x.beginPath(); x.arc(cx, cy, R - 70, 0, Math.PI * 2); x.stroke();
    for (let k = 0; k < 36; k++) { const a = k / 36 * Math.PI * 2; x.beginPath(); x.moveTo(cx + Math.cos(a) * (R - 70), cy + Math.sin(a) * (R - 70)); x.lineTo(cx + Math.cos(a) * (R - 58), cy + Math.sin(a) * (R - 58)); x.stroke(); }
    // ring text
    const ring = `${ctx.NAME} · MISSION ${ctx.PERIOD} · `.toUpperCase(); x.fillStyle = fg; x.font = `700 26px ${mono}`; x.textAlign = "center"; x.textBaseline = "middle";
    const rr = R - 36, step = (Math.PI * 2) / Math.max(ring.length, 40);
    for (let k = 0; k < ring.length; k++) { const a = -Math.PI / 2 + (k - ring.length / 2) * step; x.save(); x.translate(cx + Math.cos(a) * rr, cy + Math.sin(a) * rr); x.rotate(a + Math.PI / 2); x.fillText(ring[k], 0, 0); x.restore(); }
    x.textBaseline = "alphabetic";
    x.fillStyle = fg; x.font = `700 200px ${mono}`; x.fillText(initials(p.name), cx, cy + 70);
    const arch = archetypeOf(p);
    x.fillStyle = amber; x.font = `700 ${ctx.fitText(x, strip(arch.title).toUpperCase(), W - 200, 60, 34, 700, mono)}px ${mono}`; x.letterSpacing = "6px"; x.fillText(strip(arch.title).toUpperCase(), cx, 820); x.letterSpacing = "0px";
    x.fillStyle = fg; x.font = `700 ${ctx.fitText(x, p.name, W - 200, 48, 28, 700, sans)}px ${sans}`; x.fillText(p.name, cx, 885);
    let y = 940; x.fillStyle = "rgba(232,241,255,.8)"; x.font = `500 26px ${sans}`;
    for (const ln of wrapText(x, strip(arch.blurb), W - 260, 26, 500, sans).slice(0, 2)) { x.fillText(ln, cx, y); y += 36; }
    const stats = shareStats(p), top = Math.max(y + 40, 1040); x.textAlign = "left";
    stats.forEach(([v, k], i) => {
      const col = i % 2, row = Math.floor(i / 2), bx = 140 + col * 420, by = top + row * 72;
      x.fillStyle = "rgba(232,241,255,.5)"; x.font = `700 18px ${mono}`; x.letterSpacing = "3px"; x.fillText(k.toUpperCase(), bx, by); x.letterSpacing = "0px";
      x.fillStyle = amber; x.font = `700 ${ctx.fitText(x, v, 360, 34, 20, 700, mono)}px ${mono}`; x.fillText(String(v), bx, by + 36);
    });
    x.textAlign = "center"; x.fillStyle = "rgba(232,241,255,.55)"; x.font = `700 20px ${mono}`; x.letterSpacing = "6px"; x.fillText(ctx.Vt("share.brand").toUpperCase(), cx, H - 60); x.letterSpacing = "0px";
    return c;
  }
  return { decorate, shareCard, shareCanvas };
})();
