// Screenshot every slide of a generated gitstalgia HTML file.
//   node scripts/screenshot.mjs <file.html> <out-dir> [person name] [--desktop]
// Needs playwright (npm i playwright; npx playwright install chromium). Honors
// PLAYWRIGHT_BROWSERS_PATH. Logs page errors and console errors to stderr.
import { chromium } from "playwright";
import { mkdirSync } from "node:fs";
import { resolve } from "node:path";

const [file, outDir, ...rest] = process.argv.slice(2);
if (!file || !outDir) { console.error("usage: screenshot.mjs <file.html> <out-dir> [person] [--desktop]"); process.exit(2); }
const desktop = rest.includes("--desktop");
const person = rest.filter(a => !a.startsWith("--"))[0];
mkdirSync(outDir, { recursive: true });
const url = "file://" + resolve(file);

const browser = await chromium.launch();
const ctx = await browser.newContext({
  viewport: desktop ? { width: 1440, height: 900 } : { width: 430, height: 932 },
  deviceScaleFactor: 2,
  reducedMotion: "reduce",
});
const page = await ctx.newPage();
const errors = [];
page.on("pageerror", e => errors.push("pageerror: " + e.message));
page.on("console", m => { if (m.type() === "error" || m.type() === "warning") errors.push(`console.${m.type()}: ${m.text()}`); });

async function shootDeck(prefix, hashFor) {
  await page.goto(url + hashFor(0));
  await page.waitForTimeout(400);
  const n = await page.evaluate(() => window.gitstalgia.player.deck.length);
  const ids = await page.evaluate(() => window.gitstalgia.player.deck.map(s => s.id));
  for (let i = 0; i < n; i++) {
    await page.evaluate(i => window.gitstalgia.player.go(i, true), i);
    await page.waitForTimeout(i === 0 ? 500 : 900);
    const name = `${prefix}-${String(i).padStart(2, "0")}-${ids[i]}${desktop ? "-desktop" : ""}.png`;
    await page.screenshot({ path: resolve(outDir, name) });
    const overflow = await page.evaluate(i => {
      const slide = document.querySelector(`.slide[data-i="${i}"]`);
      if (!slide) return null;
      const over = slide.scrollHeight - slide.clientHeight;
      const wide = [...slide.querySelectorAll("*")].filter(e => e.getBoundingClientRect().right > slide.getBoundingClientRect().right + 1).length;
      return { over, wide };
    }, i);
    if (overflow && (overflow.over > 2 || overflow.wide)) console.error(`${name}: overflow ${JSON.stringify(overflow)}`);
  }
  console.log(`${prefix}: ${n} slides`);
}

await shootDeck("repo", i => `#repo&s=${i}`);
if (person) {
  await shootDeck("me", i => `#me=${encodeURIComponent(person)}&s=${i}`);
  // the share PNG, as the Download button would produce it
  const dataUrl = await page.evaluate(() => window.gitstalgia.renderShareCanvas(window.gitstalgia.player.person).toDataURL("image/png"));
  const { writeFileSync } = await import("node:fs");
  writeFileSync(resolve(outDir, "share-card.png"), Buffer.from(dataUrl.split(",")[1], "base64"));
}
if (errors.length) { console.error("Page errors:\n" + errors.join("\n")); }
await browser.close();
process.exit(errors.some(e => e.startsWith("pageerror")) ? 1 : 0);
