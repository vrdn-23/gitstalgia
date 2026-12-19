// Compose README gallery tiles: one PNG per theme made of its two best slides side by side.
//   node scripts/gallery.mjs <shots-root> <out-dir> <theme> [theme...]
// Expects <shots-root>/<theme>/<slide>.png from screenshot.mjs; PICKS names the slides per theme.
import { chromium } from "playwright";
import { resolve } from "node:path";
import { existsSync, mkdirSync, writeFileSync } from "node:fs";

const PICKS = {
  wrapped: ["repo-05-clocks", "me-11-share"],
  "one-piece": ["repo-00-cover", "me-11-share"],
  terminal: ["repo-05-clocks", "me-11-share"],
  broadsheet: ["repo-00-cover", "me-11-share"],
  arcade: ["me-03-glance", "me-11-share"],
  "mission-control": ["repo-11-shoutouts", "me-11-share"],
  casefile: ["repo-11-shoutouts", "me-11-share"],
  tarot: ["me-10-archetype", "me-11-share"],
  "retro-os": ["repo-05-clocks", "me-11-share"],
};
const [root, outDir, ...themes] = process.argv.slice(2);
if (!root || !outDir || !themes.length) { console.error("usage: gallery.mjs <shots-root> <out-dir> <theme>..."); process.exit(2); }
mkdirSync(outDir, { recursive: true });
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 860, height: 932 }, deviceScaleFactor: 1 });
for (const t of themes) {
  const imgs = (PICKS[t] || ["repo-00-cover", "me-11-share"]).map(n => resolve(root, t, n + ".png")).filter(existsSync);
  if (imgs.length < 2) { console.error(`${t}: missing screenshots`); continue; }
  const html = `<style>body{margin:0;background:#111;display:flex}img{width:430px;height:932px;display:block}</style>${imgs.map(i => `<img src="file://${i}">`).join("")}`;
  const tmp = resolve(outDir, `.${t}.html`); writeFileSync(tmp, html);
  await page.goto("file://" + tmp); await page.waitForTimeout(200);
  await page.screenshot({ path: resolve(outDir, `${t}.png`) });
  console.log(`${t}.png`);
}
await browser.close();
