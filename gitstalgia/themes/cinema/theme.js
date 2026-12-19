/* Cinema theme hooks: letterbox bars, rolling end credits on the shoutouts scene, a one-sheet poster. */
window.gitstalgiaTheme = (() => {
  function decorate(node, slide, i, ctx) {
    node.append(ctx.el("span", { class: "bar-b", "aria-hidden": "true" }));
    if (slide.id === "shoutouts") {
      const parts = [...node.querySelectorAll(".board-title, .board, .foot")];
      if (!parts.length) return;
      const roll = ctx.el("div", { class: "roll" }, parts), box = ctx.el("div", { class: "credits ui" }, roll);
      parts[0] && node.insertBefore(box, node.querySelector(".spacer:not(.top)") || null);
    }
  }
  function shareCard(p, ctx) {
    const { el, esc, Vt, archetypeOf, shareStats } = ctx, arch = archetypeOf(p), stats = shareStats(p);
    const billing = stats.map(([v, k]) => `${esc(k)} <b>${esc(v)}</b>`).join(" · ");
    return el("div", { class: "share onesheet", id: "sharecard" },
      el("div", { class: "pres" }, `${ctx.NAME} presents · ${ctx.PERIOD}`),
      el("div", { class: "star" }, p.name),
      el("div", { class: "as" }, "as"),
      el("div", { class: "arch" }, arch.title),
      el("div", { class: "blurb", html: arch.blurb }),
      el("div", { class: "billing", html: billing }),
      el("div", { class: "brand" }, Vt("share.brand")));
  }
  function shareCanvas(p, ctx) {
    const { archetypeOf, shareStats, wrapText, cssVar, strip } = ctx;
    const W = 1080, H = 1350, c = document.createElement("canvas"); c.width = W; c.height = H;
    const x = c.getContext("2d"), display = cssVar("--display", "Futura, sans-serif"), body = cssVar("--font", "Georgia, serif");
    const g = x.createRadialGradient(W / 2, 400, 50, W / 2, 500, 900); g.addColorStop(0, "#2a1510"); g.addColorStop(1, "#000");
    x.fillStyle = g; x.fillRect(0, 0, W, H);
    x.strokeStyle = "rgba(245,245,240,.3)"; x.lineWidth = 2; x.strokeRect(40, 40, W - 80, H - 80);
    x.textAlign = "center";
    const t = (s, y, size, color, weight = 500, spacing = "0px", f = display) => { x.fillStyle = color; x.font = `${weight} ${size}px ${f}`; x.letterSpacing = spacing; x.fillText(s, W / 2, y); x.letterSpacing = "0px"; };
    t(`${ctx.NAME} PRESENTS · ${ctx.PERIOD}`.toUpperCase(), 170, 24, "rgba(245,245,240,.7)", 500, "10px");
    let y = 330; x.font = `700 92px ${display}`;
    for (const ln of wrapText(x, p.name.toUpperCase(), W - 200, 92, 700, display).slice(0, 2)) { t(ln, y, 92, "#f5f5f0", 700, "6px"); y += 104; }
    t("AS", y + 10, 24, "rgba(245,245,240,.7)", 500, "12px"); y += 80;
    const arch = archetypeOf(p); x.font = `700 60px ${display}`;
    for (const ln of wrapText(x, strip(arch.title).toUpperCase(), W - 200, 60, 700, display)) { t(ln, y, 60, "#e8c547", 700, "8px"); y += 70; }
    y += 10; x.font = `italic 30px ${body}`;
    for (const ln of wrapText(x, strip(arch.blurb), W - 220, 30, 400, body).slice(0, 3)) { t(ln, y, 30, "rgba(245,245,240,.85)", 400, "0px", body); y += 42; }
    // billing block
    const stats = shareStats(p);
    const bTop = Math.max(y + 40, H - 420);
    x.fillStyle = "rgba(245,245,240,.3)"; x.fillRect(120, bTop, W - 240, 2);
    stats.forEach(([v, k], i) => {
      const cx = i % 2 ? W * .72 : W * .28, by = bTop + 70 + Math.floor(i / 2) * 104;
      x.fillStyle = "rgba(245,245,240,.6)"; x.font = `500 18px ${display}`; x.letterSpacing = "6px"; x.fillText(k.toUpperCase(), cx, by);
      x.fillStyle = "#f5f5f0"; x.font = `700 ${ctx.fitText(x, String(v).toUpperCase(), W * .38, 30, 18, 700, display)}px ${display}`; x.letterSpacing = "3px"; x.fillText(String(v).toUpperCase(), cx, by + 38); x.letterSpacing = "0px";
    });
    t(ctx.Vt("share.brand").toUpperCase(), H - 90, 20, "#e8c547", 700, "10px");
    return c;
  }
  return { decorate, shareCard, shareCanvas };
})();
