// Compose README gallery tiles: one PNG per theme made of two slide screenshots side by side.
//   node scripts/gallery.mjs <shots-root> <out-dir> <theme> [theme...]
// Expects <shots-root>/<theme>/repo-00-cover.png and me-11-share.png (from screenshot.mjs).
import { chromium } from "playwright";
import { resolve } from "node:path";
import { existsSync, mkdirSync, writeFileSync } from "node:fs";

const [root, outDir, ...themes] = process.argv.slice(2);
if (!root || !outDir || !themes.length) { console.error("usage: gallery.mjs <shots-root> <out-dir> <theme>..."); process.exit(2); }
mkdirSync(outDir, { recursive: true });
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 860, height: 932 }, deviceScaleFactor: 1 });
for (const t of themes) {
  const imgs = ["repo-00-cover", "me-11-share"].map(n => resolve(root, t, n + ".png")).filter(existsSync);
  if (imgs.length < 2) { console.error(`${t}: missing screenshots`); continue; }
  const html = `<style>body{margin:0;background:#111;display:flex}img{width:430px;height:932px;display:block}</style>${imgs.map(i => `<img src="file://${i}">`).join("")}`;
  const tmp = resolve(outDir, `.${t}.html`); writeFileSync(tmp, html);
  await page.goto("file://" + tmp); await page.waitForTimeout(200);
  await page.screenshot({ path: resolve(outDir, `${t}.png`) });
  console.log(`${t}.png`);
}
await browser.close();
