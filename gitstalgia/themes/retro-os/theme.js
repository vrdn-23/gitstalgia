/* Retro OS theme hooks: the share PNG is a dialog box on a teal desktop. */
window.gitstalgiaTheme = (() => {
  function bevel(x, X, Y, W, H, sunken) {
    x.fillStyle = "#c0c0c0"; x.fillRect(X, Y, W, H);
    x.fillStyle = sunken ? "#808080" : "#ffffff"; x.fillRect(X, Y, W, 3); x.fillRect(X, Y, 3, H);
    x.fillStyle = sunken ? "#ffffff" : "#404040"; x.fillRect(X, Y + H - 3, W, 3); x.fillRect(X + W - 3, Y, 3, H);
    if (!sunken) { x.fillStyle = "#000"; x.fillRect(X + W, Y + 2, 2, H); x.fillRect(X + 2, Y + H, W, 2); }
  }
  function shareCanvas(p, ctx) {
    const { archetypeOf, shareStats, wrapText, cssVar, strip } = ctx;
    const W = 1080, H = 1350, c = document.createElement("canvas"); c.width = W; c.height = H;
    const x = c.getContext("2d"), font = cssVar("--font", "Tahoma, sans-serif");
    x.fillStyle = "#008080"; x.fillRect(0, 0, W, H);
    // window
    const wx = 70, wy = 220, ww = W - 140, wh = 900;
    bevel(x, wx, wy, ww, wh, false);
    const g = x.createLinearGradient(wx, 0, wx + ww, 0); g.addColorStop(0, "#000080"); g.addColorStop(1, "#1084d0");
    x.fillStyle = g; x.fillRect(wx + 8, wy + 8, ww - 16, 54);
    x.fillStyle = "#fff"; x.font = `700 30px ${font}`; x.textBaseline = "middle"; x.fillText(`About ${ctx.NAME} · ${ctx.PERIOD}`, wx + 24, wy + 35);
    bevel(x, wx + ww - 60, wy + 16, 40, 38, false); x.fillStyle = "#000"; x.font = `700 26px ${font}`; x.textAlign = "center"; x.fillText("×", wx + ww - 40, wy + 34); x.textAlign = "left";
    // left brand band
    x.fillStyle = "#000080"; x.fillRect(wx + 8, wy + 62, 150, wh - 70);
    x.save(); x.translate(wx + 100, wy + wh - 40); x.rotate(-Math.PI / 2); x.fillStyle = "#fff"; x.font = `700 44px ${font}`; x.fillText("gitstalgia", 0, 0); x.restore();
    x.textBaseline = "alphabetic";
    let y = wy + 150; const left = wx + 200;
    x.fillStyle = "#000"; x.font = `700 56px ${font}`;
    for (const ln of wrapText(x, p.name, ww - 240, 56, 700, font).slice(0, 2)) { x.fillText(ln, left, y); y += 64; }
    const arch = archetypeOf(p);
    x.fillStyle = "#000080"; x.font = `700 40px ${font}`; x.fillText(strip(arch.title), left, y + 10); y += 62;
    x.fillStyle = "#000"; x.font = `26px ${font}`;
    for (const ln of wrapText(x, strip(arch.blurb), ww - 240, 26, 400, font)) { x.fillText(ln, left, y); y += 36; }
    y += 20;
    const stats = shareStats(p);
    bevel(x, left, y, ww - 240, 330, true);
    x.fillStyle = "#fff"; x.fillRect(left + 3, y + 3, ww - 246, 324);
    stats.forEach(([v, k], i) => {
      const cx = left + 30 + (i % 2) * ((ww - 240) / 2), cy = y + 70 + Math.floor(i / 2) * 100;
      const colW = (ww - 240) / 2 - 50;
      x.fillStyle = "#000"; x.font = `700 ${ctx.fitText(x, v, colW, 40, 20, 700, font)}px ${font}`; x.fillText(String(v), cx, cy);
      x.font = `22px ${font}`; x.fillText(k, cx, cy + 32);
    });
    bevel(x, wx + ww - 260, wy + wh - 90, 180, 56, false);
    x.fillStyle = "#000"; x.font = `28px ${font}`; x.textAlign = "center"; x.fillText("OK", wx + ww - 170, wy + wh - 52); x.textAlign = "left";
    // taskbar
    bevel(x, 0, H - 70, W, 70, false);
    bevel(x, 10, H - 60, 150, 50, false); x.fillStyle = "#000"; x.font = `700 26px ${font}`; x.fillText("Start", 56, H - 26);
    x.fillStyle = "#f00"; x.fillRect(22, H - 48, 12, 12); x.fillStyle = "#0a0"; x.fillRect(34, H - 48, 12, 12); x.fillStyle = "#00f"; x.fillRect(22, H - 36, 12, 12); x.fillStyle = "#ff0"; x.fillRect(34, H - 36, 12, 12);
    bevel(x, W - 220, H - 60, 210, 50, true); x.font = `24px ${font}`; x.fillStyle = "#000"; x.fillText(ctx.META.generated_at, W - 200, H - 26);
    return c;
  }
  return { shareCanvas };
})();
