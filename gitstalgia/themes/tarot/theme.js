/* Tarot theme hooks: corner stars, Major Arcana numerals, a card-face share card and its PNG. */
window.gitstalgiaTheme = (() => {
  const NUMERAL = { engine: "XIX", firefighter: "VIII", gardener: "III", architect: "I", marathoner: "VII", polyglot: "X",
    librarian: "II", reviewer: "XI", steady: "XIV", newcomer: "0", cameo: "IX" };
  const SIGIL = { engine: "☉", firefighter: "∞", gardener: "♀", architect: "∴", marathoner: "⇶", polyglot: "✴", librarian: "☾", reviewer: "⚖", steady: "⧖", newcomer: "✦", cameo: "✧" };

  function decorate(node, slide, i, ctx) {
    for (const c of ["tl", "tr", "bl", "br"]) node.append(ctx.el("span", { class: "corner " + c, "aria-hidden": "true" }, "✦"));
    if (slide.id === "archetype" && slide.person) { const eb = node.querySelector(".eyebrow"), n = NUMERAL[slide.person.archetype.id]; if (eb && n) eb.textContent = `${n} · ${eb.textContent}`; }
  }
  function shareCard(p, ctx) {
    const { el, Vt, archetypeOf, shareStats } = ctx, arch = archetypeOf(p), id = p.archetype.id;
    return el("div", { class: "share arcana", id: "sharecard" },
      el("div", { class: "num" }, NUMERAL[id] || "✦"),
      el("div", { class: "sigil", "aria-hidden": "true" }, SIGIL[id] || "✦"),
      el("div", {}, el("div", { class: "arch" }, arch.title), el("div", { class: "name" }, `${p.name} · ${ctx.NAME} · ${ctx.PERIOD}`), el("div", { class: "blurb", html: arch.blurb })),
      el("div", { class: "grid" }, shareStats(p).slice(0, 6).map(([v, k]) => el("div", {}, el("div", { class: "v" }, v), el("div", { class: "k" }, k)))),
      el("div", { class: "brand" }, Vt("share.brand")));
  }
  function shareCanvas(p, ctx) {
    const { archetypeOf, shareStats, wrapText, cssVar, strip } = ctx;
    const W = 1080, H = 1350, c = document.createElement("canvas"); c.width = W; c.height = H;
    const x = c.getContext("2d"), font = cssVar("--font", "Georgia, serif"), ink = "#1b1038", gold = "#b08d2e", dim = "#8a6a14";
    x.fillStyle = "#1b1038"; x.fillRect(0, 0, W, H);
    const g = x.createLinearGradient(0, 0, 0, H); g.addColorStop(0, "#f1e7d0"); g.addColorStop(1, "#e9dcbf");
    const rr = (X, Y, Wd, Ht, r) => { x.beginPath(); x.roundRect(X, Y, Wd, Ht, r); };
    rr(60, 60, W - 120, H - 120, 36); x.fillStyle = g; x.fill();
    x.strokeStyle = gold; x.lineWidth = 4; rr(84, 84, W - 168, H - 168, 26); x.stroke(); x.lineWidth = 2; rr(100, 100, W - 200, H - 200, 20); x.stroke();
    x.fillStyle = gold; x.font = `28px ${font}`; x.textAlign = "center";
    for (const [cx, cy] of [[130, 130], [W - 130, 130], [130, H - 130], [W - 130, H - 130]]) x.fillText("✦", cx, cy + 10);
    const id = p.archetype.id, arch = archetypeOf(p);
    x.fillStyle = dim; x.font = `700 40px ${font}`; x.letterSpacing = "12px"; x.fillText(NUMERAL[id] || "✦", W / 2, 210); x.letterSpacing = "0px";
    x.strokeStyle = gold; x.lineWidth = 2; x.beginPath(); x.arc(W / 2, 470, 190, 0, Math.PI * 2); x.stroke();
    const rg = x.createRadialGradient(W / 2, 430, 10, W / 2, 470, 190); rg.addColorStop(0, "#fff6dc"); rg.addColorStop(1, "rgba(255,246,220,0)"); x.fillStyle = rg; x.fill();
    x.fillStyle = ink; x.font = `700 200px ${font}`; x.fillText(SIGIL[id] || "✦", W / 2, 545);
    let y = 760; x.font = `700 64px ${font}`; x.letterSpacing = "4px";
    for (const ln of wrapText(x, strip(arch.title).toUpperCase(), W - 260, 64, 700, font)) { x.fillText(ln, W / 2, y); y += 72; }
    x.letterSpacing = "0px"; x.fillStyle = "#3b2a66"; x.font = `italic 32px ${font}`;
    for (const ln of wrapText(x, `${p.name} · ${ctx.NAME} · ${ctx.PERIOD}`, W - 240, 32, 400, font).slice(0, 2)) { x.fillText(ln, W / 2, y + 8); y += 42; }
    x.font = `italic 27px ${font}`; y += 8;
    for (const ln of wrapText(x, strip(arch.blurb), W - 240, 27, 400, font).slice(0, 3)) { x.fillText(ln, W / 2, y + 8); y += 36; }
    const stats = shareStats(p).slice(0, 6), top = H - 290, colW = (W - 240) / 3;
    x.strokeStyle = gold; x.beginPath(); x.moveTo(140, top - 60); x.lineTo(W - 140, top - 60); x.stroke();
    stats.forEach(([v, k], i) => {
      const cx = 120 + colW * (i % 3) + colW / 2, cy = top + Math.floor(i / 3) * 84;
      x.fillStyle = ink; x.font = `700 ${ctx.fitText(x, v, colW - 16, 38, 20, 700, font)}px ${font}`; x.fillText(String(v), cx, cy);
      x.fillStyle = dim; x.font = `700 16px ${font}`; x.letterSpacing = "3px"; x.fillText(k.toUpperCase(), cx, cy + 28); x.letterSpacing = "0px";
    });
    x.fillStyle = dim; x.font = `700 18px ${font}`; x.letterSpacing = "8px"; x.fillText(ctx.Vt("share.brand").toUpperCase(), W / 2, H - 128); x.letterSpacing = "0px";
    return c;
  }
  return { decorate, shareCard, shareCanvas };
})();
