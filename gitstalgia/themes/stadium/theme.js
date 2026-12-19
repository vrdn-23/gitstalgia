/* Stadium theme hooks: a jersey number on the player's chapter, a trading card and its PNG. */
window.gitstalgiaTheme = (() => {
  const initials = name => name.trim().split(/\s+/).slice(0, 2).map(w => w[0] || "").join("").toUpperCase() || "?";
  function decorate(node, slide, i, ctx) {
    if (slide.id === "hello" && slide.person) node.append(ctx.el("div", { class: "jersey", "aria-hidden": "true" }, String(slide.person.rank || 1)));
  }
  function shareCard(p, ctx) {
    const { el, Vt, archetypeOf, shareStats } = ctx, arch = archetypeOf(p);
    return el("div", { class: "share tcard", id: "sharecard" },
      el("div", { class: "top" }, el("span", {}, `${ctx.NAME} · ${ctx.PERIOD}`), el("span", { class: "num" }, `#${p.rank}`)),
      el("div", { class: "photo", "aria-hidden": "true" }, initials(p.name)),
      el("div", { class: "name" }, p.name),
      el("div", { class: "pos" }, arch.title),
      el("div", { class: "blurb", html: arch.blurb }),
      el("table", {}, shareStats(p).map(([v, k]) => el("tr", {}, el("td", {}, k), el("td", {}, v)))),
      el("div", { class: "brand" }, `${Vt("share.brand")} · season stats`));
  }
  function shareCanvas(p, ctx) {
    const { archetypeOf, shareStats, wrapText, cssVar, strip } = ctx;
    const W = 1080, H = 1350, c = document.createElement("canvas"); c.width = W; c.height = H;
    const x = c.getContext("2d"), display = cssVar("--display", "Impact, sans-serif"), body = cssVar("--font", "Helvetica, Arial, sans-serif");
    x.fillStyle = "#06110a"; x.fillRect(0, 0, W, H);
    x.fillStyle = "#ffd400"; x.beginPath(); x.roundRect(40, 40, W - 80, H - 80, 40); x.fill();
    x.fillStyle = "#0b1526"; x.beginPath(); x.roundRect(52, 52, W - 104, H - 104, 34); x.fill();
    const g = x.createLinearGradient(0, 60, 0, H - 60); g.addColorStop(0, "#0b2e6b"); g.addColorStop(.55, "#0b2e6b"); g.addColorStop(.551, "#0b5d2a"); g.addColorStop(1, "#0f7a37");
    x.fillStyle = g; x.beginPath(); x.roundRect(64, 64, W - 128, H - 128, 28); x.fill();
    // photo panel with pitch stripes
    x.save(); x.beginPath(); x.roundRect(110, 200, W - 220, 460, 20); x.clip();
    x.fillStyle = "#0f7a37"; x.fillRect(110, 200, W - 220, 460);
    for (let y = 200; y < 660; y += 56) { x.fillStyle = "rgba(255,255,255,.06)"; x.fillRect(110, y, W - 220, 28); }
    x.strokeStyle = "rgba(255,255,255,.25)"; x.lineWidth = 4; x.beginPath(); x.arc(W / 2, 660, 170, Math.PI, 0); x.stroke();
    x.fillStyle = "rgba(255,255,255,.92)"; x.font = `260px ${display}`; x.textAlign = "center"; x.fillText(initials(p.name), W / 2, 520);
    x.restore();
    x.fillStyle = "#ffd400"; x.font = `34px ${display}`; x.textAlign = "left"; x.letterSpacing = "4px"; x.fillText(`${ctx.NAME} · ${ctx.PERIOD}`.toUpperCase(), 110, 150); x.letterSpacing = "0px";
    x.fillStyle = "#fff"; x.font = `110px ${display}`; x.textAlign = "right"; x.fillText(`#${p.rank}`, W - 110, 170); x.textAlign = "left";
    let y = 760; x.fillStyle = "#fff"; x.font = `84px ${display}`;
    for (const ln of wrapText(x, p.name.toUpperCase(), W - 220, 84, 400, display).slice(0, 2)) { x.fillText(ln, 110, y); y += 88; }
    const arch = archetypeOf(p);
    x.fillStyle = "#ffd400"; x.font = `40px ${display}`; x.letterSpacing = "5px"; x.fillText(strip(arch.title).toUpperCase(), 110, y + 4); x.letterSpacing = "0px"; y += 56;
    x.fillStyle = "rgba(255,255,255,.9)"; x.font = `600 27px ${body}`;
    for (const ln of wrapText(x, strip(arch.blurb), W - 220, 27, 600, body).slice(0, 3)) { x.fillText(ln, 110, y); y += 36; }
    const stats = shareStats(p), rowH = Math.min(58, Math.floor((H - 150 - (y + 20)) / stats.length));
    y = H - 150 - rowH * stats.length + rowH;
    stats.forEach(([v, k]) => { x.fillStyle = "rgba(255,255,255,.25)"; x.fillRect(110, y - 34, W - 220, 2); x.fillStyle = "#fff"; x.font = `700 26px ${body}`; x.fillText(k.toUpperCase(), 110, y); x.fillStyle = "#ffd400"; x.font = `${ctx.fitText(x, String(v).toUpperCase(), 480, 34, 20, 400, display)}px ${display}`; x.textAlign = "right"; x.fillText(String(v).toUpperCase(), W - 110, y + 2); x.textAlign = "left"; y += rowH; });
    x.fillStyle = "rgba(255,255,255,.7)"; x.font = `22px ${display}`; x.letterSpacing = "6px"; x.fillText(`${ctx.Vt("share.brand").toUpperCase()} · SEASON STATS`, 110, H - 100); x.letterSpacing = "0px";
    return c;
  }
  return { decorate, shareCard, shareCanvas };
})();
