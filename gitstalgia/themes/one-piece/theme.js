/* One Piece theme hooks: minimal line-art decorations (straw hat, ship, Log Pose, Devil Fruit, Poneglyph,
   treasure chest, island, waves, skull and crossbones, compass), the WANTED poster card and its PNG painter.
   Everything is drawn from primitives here; no artwork is embedded. */
window.gitstalgiaTheme = (() => {
  const bounty = p => p.commits * 1_000_000 + (p.lines.added + p.lines.removed) * 1_000;
  const initials = name => name.trim().split(/\s+/).slice(0, 2).map(w => w[0] || "").join("").toUpperCase() || "?";
  const ns = "http://www.w3.org/2000/svg";
  const S = (tag, attrs, ...kids) => { const n = document.createElementNS(ns, tag); for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v); n.append(...kids); return n; };
  const art = (cls, w, h, ...kids) => S("svg", { viewBox: `0 0 ${w} ${h}`, class: "art " + cls, "aria-hidden": "true" }, ...kids);

  const compass = () => {
    const g = art("compass", 100, 100);
    g.append(S("circle", { cx: 50, cy: 50, r: 46 }), S("circle", { cx: 50, cy: 50, r: 36 }), S("circle", { cx: 50, cy: 50, r: 4 }));
    for (let i = 0; i < 16; i++) { const a = (i / 16) * Math.PI * 2, r1 = i % 4 ? 38 : 30; g.append(S("line", { x1: 50 + Math.sin(a) * r1, y1: 50 - Math.cos(a) * r1, x2: 50 + Math.sin(a) * 46, y2: 50 - Math.cos(a) * 46 })); }
    g.append(S("path", { d: "M50 6 L56 44 L50 50 L44 44 Z", class: "fill-accent" }), S("path", { d: "M50 94 L56 56 L50 50 L44 56 Z", class: "fill" }), S("path", { d: "M6 50 L44 44 L50 50 L44 56 Z", class: "fill" }), S("path", { d: "M94 50 L56 44 L50 50 L56 56 Z", class: "fill" }));
    return g;
  };
  const hat = () => art("hat", 120, 80,
    S("ellipse", { cx: 60, cy: 58, rx: 56, ry: 14 }),                       // brim
    S("path", { d: "M26 56 C26 28 42 18 60 18 C78 18 94 28 94 56" }),         // crown
    S("path", { d: "M27 50 C40 44 80 44 93 50", class: "stroke-accent thick" }),  // ribbon
    S("path", { d: "M34 60 C44 66 76 66 86 60", class: "thin" }));
  const ship = () => art("ship", 140, 110,
    S("path", { d: "M10 70 L130 70 L118 98 L28 98 Z" }),                      // hull
    S("path", { d: "M10 70 C6 60 6 52 12 44", class: "thin" }),
    S("line", { x1: 60, y1: 70, x2: 60, y2: 10 }), S("line", { x1: 98, y1: 70, x2: 98, y2: 26 }),
    S("path", { d: "M60 14 L60 56 L24 56 C40 44 40 26 60 14 Z" }),            // main sail
    S("path", { d: "M98 30 L98 58 L72 58 C84 50 84 38 98 30 Z" }),            // aft sail
    S("path", { d: "M60 10 L80 14 L60 20 Z", class: "fill-accent" }),         // flag
    S("path", { d: "M0 104 Q12 96 24 104 T48 104 T72 104 T96 104 T120 104 T140 104", class: "thin" }));
  const logpose = () => art("logpose", 100, 100,
    S("rect", { x: 10, y: 60, width: 80, height: 24, rx: 10 }),              // wristband
    S("circle", { cx: 50, cy: 46, r: 26 }), S("circle", { cx: 50, cy: 46, r: 30, class: "thin" }),
    S("line", { x1: 50, y1: 46, x2: 66, y2: 30, class: "stroke-accent thick" }), S("circle", { cx: 50, cy: 46, r: 3, class: "fill" }));
  const chest = () => art("chest", 120, 100,
    S("path", { d: "M10 44 L10 90 L110 90 L110 44 Z" }), S("path", { d: "M10 44 C10 22 30 12 60 12 C90 12 110 22 110 44 Z" }),
    S("line", { x1: 10, y1: 44, x2: 110, y2: 44 }), S("rect", { x: 50, y: 38, width: 20, height: 20, rx: 3, class: "fill-accent" }),
    S("line", { x1: 36, y1: 12, x2: 36, y2: 90, class: "thin" }), S("line", { x1: 84, y1: 12, x2: 84, y2: 90, class: "thin" }));
  const fruit = () => {
    const g = art("fruit", 100, 110, S("circle", { cx: 50, cy: 62, r: 40 }), S("path", { d: "M50 22 C50 12 56 6 66 4", class: "thick" }), S("path", { d: "M66 4 C58 4 52 8 50 16 C58 16 64 12 66 4 Z", class: "fill" }));
    for (const [cx, cy] of [[34, 50], [62, 44], [40, 78], [68, 76]]) g.append(S("path", { d: `M${cx} ${cy} c6 -6 14 0 8 8 c-5 5 -12 0 -8 -6 c3 -4 8 -1 6 3`, class: "thin" }));
    return g;
  };
  const slab = () => {
    const g = art("slab", 90, 120, S("path", { d: "M14 6 L76 6 L82 14 L82 114 L8 114 L8 14 Z" }));
    for (let r = 0; r < 5; r++) for (let c = 0; c < 3; c++) g.append(S("rect", { x: 18 + c * 20, y: 18 + r * 18, width: 12, height: 10, rx: 2, class: (r + c) % 3 ? "thin" : "fill" }));
    return g;
  };
  const island = () => art("island", 140, 100,
    S("path", { d: "M8 88 C30 60 110 60 132 88 Z" }), S("path", { d: "M84 86 C84 60 82 44 72 28", class: "thick" }),
    ...[[-1, 0], [1, 0], [-1, 1], [1, 1]].map(([dx, k]) => S("path", { d: `M72 28 c${dx * 10} ${-8 - k * 6} ${dx * 24} ${-4 - k * 6} ${dx * 30} ${k * 6}`, class: "thin" })),
    S("path", { d: "M0 94 Q12 86 24 94 T48 94 T72 94 T96 94 T120 94 T140 94", class: "thin" }));
  const waves = () => { const g = art("waves", 400, 40); for (let r = 0; r < 3; r++) g.append(S("path", { d: `M-10 ${12 + r * 10} ${Array.from({ length: 11 }, (_, i) => `Q${i * 40 + 10} ${2 + r * 10} ${i * 40 + 30} ${12 + r * 10}`).join(" ")}`, class: r ? "thin" : "" })); return g; };
  const jolly = () => art("jolly", 100, 100,
    S("path", { d: "M14 78 L86 42 M14 42 L86 78", class: "thick" }),
    S("ellipse", { cx: 50, cy: 40, rx: 26, ry: 24, class: "fill" }), S("rect", { x: 36, y: 56, width: 28, height: 14, rx: 3, class: "fill" }),
    S("circle", { cx: 40, cy: 40, r: 6, class: "hole" }), S("circle", { cx: 60, cy: 40, r: 6, class: "hole" }), S("path", { d: "M50 46 L46 54 L54 54 Z", class: "hole" }),
    ...[43, 50, 57].map(x => S("rect", { x: x - 1.5, y: 58, width: 3, height: 10, class: "hole" })),
    S("path", { d: "M28 20 C36 6 64 6 72 20", class: "stroke-accent thick" }));   // the hat band on the skull
  const anchor = () => art("anchor", 100, 110,
    S("circle", { cx: 50, cy: 14, r: 8 }), S("line", { x1: 50, y1: 22, x2: 50, y2: 96 }), S("line", { x1: 28, y1: 38, x2: 72, y2: 38, class: "thick" }),
    S("path", { d: "M14 62 C18 86 36 98 50 98 C64 98 82 86 86 62 L76 66 C74 80 62 88 50 88 C38 88 26 80 24 66 Z" }));

  const DECO = {
    cover: [hat, "hero-art"], hello: [hat, "hero-art"], headline: [compass, "corner"], rhythm: [logpose, "corner"], bigday: [waves, "foot-art"],
    streak: [ship, "corner"], clocks: [waves, "foot-art"], words: [compass, "corner"], languages: [slab, "corner"], hotspots: [island, "corner"],
    ai: [fruit, "corner"], robots: [anchor, "corner"], newcomers: [island, "corner"], shoutouts: [jolly, "corner"], shipped: [chest, "corner"],
    picker: [compass, "corner"], outro: [ship, "hero-art"], number: [waves, "foot-art"], footprint: [chest, "corner"], glance: [logpose, "corner"],
    people: [hat, "corner"], firsts: [island, "corner"], archetype: [jolly, "hero-art"],
  };
  function decorate(node, slide) {
    const d = DECO[slide.id]; if (!d) return;
    const [make, place] = d, box = document.createElement("div");
    box.className = "deco " + place; box.setAttribute("aria-hidden", "true"); box.append(make());
    node.append(box);
  }

  function shareCard(p, ctx) {
    const { el, fmt, Vt, archetypeOf, shareStats } = ctx;
    const arch = archetypeOf(p), b = fmt(bounty(p));
    return el("div", { class: "share poster", id: "sharecard" },
      el("div", { class: "wanted" }, "WANTED"),
      el("div", { class: "doa" }, "DEAD OR ALIVE"),
      el("div", { class: "mug", "aria-hidden": "true" }, initials(p.name), el("span", { class: "mug-hat" }, hat())),
      el("div", { class: "name" }, p.name),
      el("div", { class: "arch" }, `${arch.title} · ${ctx.NAME} · ${ctx.PERIOD}`),
      el("div", { class: "bounty" + (b.length > 11 ? " long" : "") }, el("small", {}, "BOUNTY"), `฿${b}`),
      el("div", { class: "grid" }, shareStats(p).slice(0, 6).map(([v, k]) => el("div", {}, el("div", { class: "v" }, v), el("div", { class: "k" }, k)))),
      el("div", { class: "brand" }, Vt("share.brand")));
  }

  function shareCanvas(p, ctx) {
    const { fmt, archetypeOf, shareStats, cssVar, strip } = ctx;
    const W = 1080, H = 1350, c = document.createElement("canvas"); c.width = W; c.height = H;
    const x = c.getContext("2d"), paper = "#efdfb8", ink = "#3a2410", seal = "#b3261e";
    const display = cssVar("--display", "Copperplate, Georgia, serif"), body = cssVar("--font", "Georgia, serif");
    const g = x.createRadialGradient(W / 2, H / 2, 100, W / 2, H / 2, 900); g.addColorStop(0, "#f3e6c4"); g.addColorStop(.6, paper); g.addColorStop(1, "#d2b47c");
    x.fillStyle = g; x.fillRect(0, 0, W, H);
    x.fillStyle = "rgba(58,36,16,.08)"; let seed = 7;
    for (let i = 0; i < 1400; i++) { seed = (seed * 16807) % 2147483647; const px = seed % W; seed = (seed * 16807) % 2147483647; const py = seed % H; x.fillRect(px, py, 2, 2); }
    x.strokeStyle = ink; x.lineWidth = 8; x.strokeRect(34, 34, W - 68, H - 68); x.lineWidth = 3; x.strokeRect(54, 54, W - 108, H - 108);
    x.fillStyle = ink; x.textAlign = "center";
    x.font = `700 150px ${display}`; x.letterSpacing = "10px"; x.fillText("WANTED", W / 2, 230);
    x.font = `700 30px ${display}`; x.letterSpacing = "14px"; x.fillText("DEAD OR ALIVE", W / 2, 285); x.letterSpacing = "0px";
    // mug box: a straw hat drawn above the initials
    x.fillStyle = "#d9bd86"; x.fillRect(300, 320, 480, 350); x.strokeStyle = ink; x.lineWidth = 5; x.strokeRect(300, 320, 480, 350);
    x.save(); x.translate(540, 395); x.lineWidth = 6; x.strokeStyle = ink; x.lineCap = "round";
    x.beginPath(); x.ellipse(0, 40, 150, 34, 0, 0, Math.PI * 2); x.stroke();
    x.beginPath(); x.moveTo(-90, 34); x.bezierCurveTo(-90, -34, -50, -58, 0, -58); x.bezierCurveTo(50, -58, 90, -34, 90, 34); x.stroke();
    x.strokeStyle = seal; x.lineWidth = 10; x.beginPath(); x.moveTo(-88, 20); x.bezierCurveTo(-50, 4, 50, 4, 88, 20); x.stroke(); x.restore();
    x.fillStyle = ink; x.font = `700 170px ${display}`; x.fillText(initials(p.name), W / 2, 625);
    const arch = archetypeOf(p);
    let y = 750; x.font = `700 ${ctx.fitText(x, p.name, W - 200, 64, 36, 700, display)}px ${display}`; x.fillText(p.name, W / 2, y); y += 70;
    x.font = `italic 500 34px ${body}`; x.fillText(strip(arch.title) + "  ·  " + ctx.NAME + "  ·  " + ctx.PERIOD, W / 2, y + 6); y += 70;
    x.fillStyle = ink; x.font = `700 24px ${display}`; x.letterSpacing = "10px"; x.fillText("BOUNTY", W / 2, y + 10); x.letterSpacing = "0px";
    x.fillStyle = seal; x.font = `700 92px ${display}`; x.letterSpacing = "2px"; x.fillText(`฿ ${fmt(bounty(p))}`, W / 2, y + 108); x.letterSpacing = "0px";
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
