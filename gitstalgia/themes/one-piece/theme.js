/* One Piece theme hooks: decorations, the WANTED poster card and its PNG painter. */
window.gitstalgiaTheme = (() => {
  const bounty = p => p.commits * 1_000_000 + (p.lines.added + p.lines.removed) * 1_000;
  const initials = name => name.trim().split(/\s+/).slice(0, 2).map(w => w[0] || "").join("").toUpperCase() || "?";
  const ns = "http://www.w3.org/2000/svg";
  const S = (tag, attrs) => { const n = document.createElementNS(ns, tag); for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v); return n; };

  function compass() {
    const g = S("svg", { viewBox: "-50 -50 100 100", class: "compass", "aria-hidden": "true" });
    g.append(S("circle", { r: 46 }), S("circle", { r: 36 }), S("circle", { r: 4 }));
    for (let i = 0; i < 16; i++) { const a = (i / 16) * Math.PI * 2, r1 = i % 4 ? 38 : 30, r2 = 46; g.append(S("line", { x1: Math.sin(a) * r1, y1: -Math.cos(a) * r1, x2: Math.sin(a) * r2, y2: -Math.cos(a) * r2 })); }
    g.append(S("path", { d: "M0 -44 L6 -6 L0 0 L-6 -6 Z", class: "n" }), S("path", { d: "M0 44 L6 6 L0 0 L-6 6 Z" }), S("path", { d: "M-44 0 L-6 -6 L0 0 L-6 6 Z" }), S("path", { d: "M44 0 L6 -6 L0 0 L6 6 Z" }));
    return g;
  }
  function jolly() {  // a plain skull and crossbones, drawn from primitives
    const g = S("svg", { viewBox: "0 0 100 100", class: "jolly", "aria-hidden": "true" });
    g.append(S("path", { d: "M14 78 L86 42 M14 42 L86 78", stroke: "currentColor", "stroke-width": 9, "stroke-linecap": "round", fill: "none", style: "stroke:var(--fg)" }));
    g.append(S("ellipse", { cx: 50, cy: 40, rx: 26, ry: 24 }), S("rect", { x: 36, y: 56, width: 28, height: 14, rx: 3 }));
    g.append(S("circle", { cx: 40, cy: 40, r: 6, style: "fill:var(--bg)" }), S("circle", { cx: 60, cy: 40, r: 6, style: "fill:var(--bg)" }), S("path", { d: "M50 46 L46 54 L54 54 Z", style: "fill:var(--bg)" }));
    for (const x of [43, 50, 57]) g.append(S("rect", { x: x - 1.5, y: 58, width: 3, height: 10, style: "fill:var(--bg)" }));
    return g;
  }

  const deco = (...kids) => { const d = document.createElement("div"); d.className = "deco"; d.setAttribute("aria-hidden", "true"); d.append(...kids); return d; };
  function decorate(node, slide) {
    if (["cover", "outro", "hello", "rhythm", "shipped"].includes(slide.id)) node.append(deco(compass()));
    if (["archetype", "shoutouts"].includes(slide.id)) node.append(deco(jolly()));
  }

  function shareCard(p, ctx) {
    const { el, fmt, Vt, archetypeOf, shareStats } = ctx;
    const arch = archetypeOf(p);
    return el("div", { class: "share poster", id: "sharecard" },
      el("div", { class: "wanted" }, "WANTED"),
      el("div", { class: "doa" }, "DEAD OR ALIVE"),
      el("div", { class: "mug", "aria-hidden": "true" }, initials(p.name)),
      el("div", { class: "name" }, p.name),
      el("div", { class: "arch" }, `${arch.title} · ${ctx.NAME} · ${ctx.PERIOD}`),
      el("div", { class: "bounty" + (fmt(bounty(p)).length > 11 ? " long" : "") }, el("small", {}, "BOUNTY"), `฿${fmt(bounty(p))}`),
      el("div", { class: "grid" }, shareStats(p).slice(0, 6).map(([v, k]) => el("div", {}, el("div", { class: "v" }, v), el("div", { class: "k" }, k)))),
      el("div", { class: "brand" }, Vt("share.brand")));
  }

  function shareCanvas(p, ctx) {
    const { fmt, archetypeOf, shareStats, wrapText, cssVar, strip } = ctx;
    const W = 1080, H = 1350, c = document.createElement("canvas"); c.width = W; c.height = H;
    const x = c.getContext("2d"), paper = "#efdfb8", ink = "#3a2410", seal = "#b3261e";
    const display = cssVar("--display", "Copperplate, Georgia, serif"), body = cssVar("--font", "Georgia, serif");
    const g = x.createRadialGradient(W / 2, H / 2, 100, W / 2, H / 2, 900); g.addColorStop(0, "#f3e6c4"); g.addColorStop(.6, paper); g.addColorStop(1, "#d2b47c");
    x.fillStyle = g; x.fillRect(0, 0, W, H);
    // speckle
    x.fillStyle = "rgba(58,36,16,.08)"; let seed = 7;
    for (let i = 0; i < 1400; i++) { seed = (seed * 16807) % 2147483647; const px = seed % W; seed = (seed * 16807) % 2147483647; const py = seed % H; x.fillRect(px, py, 2, 2); }
    // frame
    x.strokeStyle = ink; x.lineWidth = 8; x.strokeRect(34, 34, W - 68, H - 68); x.lineWidth = 3; x.strokeRect(54, 54, W - 108, H - 108);
    x.fillStyle = ink; x.textAlign = "center";
    x.font = `700 150px ${display}`; x.letterSpacing = "10px"; x.fillText("WANTED", W / 2, 230);
    x.font = `700 30px ${display}`; x.letterSpacing = "14px"; x.fillText("DEAD OR ALIVE", W / 2, 285); x.letterSpacing = "0px";
    // mug box with initials
    x.fillStyle = "#d9bd86"; x.fillRect(300, 320, 480, 350); x.strokeStyle = ink; x.lineWidth = 5; x.strokeRect(300, 320, 480, 350);
    x.fillStyle = ink; x.font = `700 200px ${display}`; x.fillText(initials(p.name), W / 2, 570);
    const arch = archetypeOf(p);
    let y = 750; x.font = `700 ${ctx.fitText(x, p.name, W - 200, 64, 36, 700, display)}px ${display}`; x.fillText(p.name, W / 2, y); y += 70;
    x.font = `italic 500 34px ${body}`; x.fillText(strip(arch.title) + "  ·  " + ctx.NAME + "  ·  " + ctx.PERIOD, W / 2, y + 6); y += 70;
    x.fillStyle = ink; x.font = `700 24px ${display}`; x.letterSpacing = "10px"; x.fillText("BOUNTY", W / 2, y + 10); x.letterSpacing = "0px";
    x.fillStyle = seal; x.font = `700 92px ${display}`; x.letterSpacing = "2px"; x.fillText(`฿ ${fmt(bounty(p))}`, W / 2, y + 108); x.letterSpacing = "0px";
    // stats row
    const stats = shareStats(p).slice(0, 6), top = Math.max(y + 180, H - 262), colW = (W - 160) / 3;
    x.strokeStyle = ink; x.lineWidth = 2; x.beginPath(); x.moveTo(80, top - 52); x.lineTo(W - 80, top - 52); x.stroke();
    stats.forEach(([v, k], i) => {
      const cx = 80 + colW * (i % 3) + colW / 2, yy = top + Math.floor(i / 3) * 78;
      x.fillStyle = ink; x.font = `700 ${ctx.fitText(x, v, colW - 20, 40, 22, 700, body)}px ${body}`; x.fillText(String(v), cx, yy);
      x.fillStyle = "#5a3a1c"; x.font = `700 15px ${display}`; x.letterSpacing = "2px"; x.fillText(k.toUpperCase(), cx, yy + 26); x.letterSpacing = "0px";
    });
    x.fillStyle = "#5a3a1c"; x.font = `700 20px ${display}`; x.letterSpacing = "6px"; x.fillText(ctx.Vt("share.brand").toUpperCase(), W / 2, H - 76);
    return c;
  }
  return { decorate, shareCard, shareCanvas };
})();
