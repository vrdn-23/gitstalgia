// Compose README gallery tiles: one PNG per theme made of its two best slides side by side.
//   node scripts/gallery.mjs <shots-root> <out-dir> <theme> [theme...]
// Expects <shots-root>/<theme>/<slide>.png from screenshot.mjs; PICKS names the slides per theme.
import { chromium } from "playwright";
import { resolve } from "node:path";
import { existsSync, mkdirSync, readdirSync, writeFileSync } from "node:fs";

// slides by deck and id (indices shift with the data, e.g. a person without a streak slide)
const PICKS = {
  wrapped: ["repo:clocks", "me:share"],
  "one-piece": ["repo:cover", "me:share"],
  terminal: ["repo:clocks", "me:share"],
  broadsheet: ["repo:cover", "me:share"],
  arcade: ["me:glance", "me:share"],
  "mission-control": ["repo:shoutouts", "me:share"],
  casefile: ["repo:shoutouts", "me:share"],
  tarot: ["me:archetype", "me:share"],
  "retro-os": ["repo:clocks", "me:share"],
};
const find = (dir, pick) => { const [deck, id] = pick.split(":"); const f = readdirSync(dir).find(n => new RegExp(`^${deck}-\\d+-${id}\\.png$`).test(n)); return f && resolve(dir, f); };
const [root, outDir, ...themes] = process.argv.slice(2);
if (!root || !outDir || !themes.length) { console.error("usage: gallery.mjs <shots-root> <out-dir> <theme>..."); process.exit(2); }
mkdirSync(outDir, { recursive: true });
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 860, height: 932 }, deviceScaleFactor: 1 });
for (const t of themes) {
  const dir = resolve(root, t);
  if (!existsSync(dir)) { console.error(`${t}: missing screenshots`); continue; }
  const imgs = (PICKS[t] || ["repo:cover", "me:share"]).map(n => find(dir, n)).filter(Boolean);
  if (imgs.length < 2) { console.error(`${t}: missing screenshots`); continue; }
  const html = `<style>body{margin:0;background:#111;display:flex}img{width:430px;height:932px;display:block}</style>${imgs.map(i => `<img src="file://${i}">`).join("")}`;
  const tmp = resolve(outDir, `.${t}.html`); writeFileSync(tmp, html);
  await page.goto("file://" + tmp); await page.waitForTimeout(200);
  await page.screenshot({ path: resolve(outDir, `${t}.png`) });
  console.log(`${t}.png`);
}
await browser.close();
