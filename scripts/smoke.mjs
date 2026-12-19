// Interaction smoke test for a generated gitstalgia page, with animations ON.
//   node scripts/smoke.mjs <file.html> [more.html ...]
// Drives each page the way a person would (real clicks and typing) in whatever
// theme and layout engine it was generated with, and exits non-zero on the first
// page that fails. Labels come from the page's own vocabulary, so every theme passes
// the same contract.
import { chromium } from "playwright";
import { resolve } from "node:path";

const files = process.argv.slice(2);
if (!files.length) { console.error("usage: smoke.mjs <file.html> [...]"); process.exit(2); }
const browser = await chromium.launch();
let failed = 0;

for (const file of files) {
  const url = "file://" + resolve(file);
  const page = await (await browser.newContext({ viewport: { width: 430, height: 932 }, hasTouch: true })).newPage();
  const failures = [];
  page.on("pageerror", e => failures.push("pageerror: " + e.message));
  const check = (cond, msg) => { if (!cond) failures.push(msg); };
  const slideId = () => page.evaluate(() => window.gitstalgia.player.deck[window.gitstalgia.player.i].id);
  const idx = () => page.evaluate(() => window.gitstalgia.player.i);
  const T = key => page.evaluate(k => { const d = document.createElement("div"); d.innerHTML = window.gitstalgia.V(k); return d.textContent; }, key);
  // a button by its own text (themes may add brackets or arrows through CSS pseudo-elements, which change the accessible name)
  const btn = async key => page.locator("button", { hasText: new RegExp(`^\\s*${(await T(key)).replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}\\s*$`) }).first();
  const settle = (ms = 450) => page.waitForTimeout(ms);
  const noWideOverflow = async what => {
    const r = await page.evaluate(() => ({ doc: document.documentElement.scrollWidth - innerWidth, card: document.querySelector(".card").scrollWidth - document.querySelector(".card").clientWidth }));
    check(r.doc <= 0 && r.card <= 0, `${what}: horizontal overflow ${JSON.stringify(r)}`);
  };

  await page.goto(url);
  await settle();
  const theme = await page.evaluate(() => window.gitstalgia.theme.name || "wrapped");
  const engine = await page.evaluate(() => window.gitstalgia.theme.engine || "stories");
  check((await slideId()) === "cover", "starts on cover");

  // 1. In-slide buttons must receive clicks.
  await (await btn("cover.find")).click();
  await settle();
  check((await slideId()) === "picker", `"${await T("cover.find")}" opens the picker (got ${await slideId()})`);

  // 2. Picker: typing filters, clicking a name opens that chapter.
  const firstName = await page.evaluate(() => window.gitstalgia.data.people[0].name);
  await page.fill("#who", firstName.slice(0, 4));
  await settle();
  check((await slideId()) === "picker", "typing in the picker does not navigate");
  await page.locator(".picker li button").first().click();
  await settle();
  check((await slideId()) === "hello", `picking a name opens the personal chapter (got ${await slideId()})`);
  check(decodeURIComponent(await page.evaluate(() => location.hash)).includes(firstName), "hash carries the person");

  // 3. Engine-specific navigation.
  if (engine === "stories") {
    await page.mouse.click(380, 600); await settle();
    check((await slideId()) === "number", "tap on right two-thirds advances");
    await page.mouse.click(40, 600); await settle();
    check((await slideId()) === "hello", "tap on left third goes back");
    for (let i = 0; i < 6; i++) { await page.mouse.click(380, 600); await page.waitForTimeout(120); }
    await page.waitForTimeout(700);
    const n = await page.evaluate(() => document.querySelectorAll(".stage .slide").length);
    check(n === 1, `one slide on stage after rapid taps (got ${n})`);
  } else if (engine === "scroll") {
    await page.evaluate(() => window.gitstalgia.player.next()); await settle(900);
    check((await slideId()) === "number", "next() moves to the second slide");
    check((await page.evaluate(() => document.querySelector(".stage").scrollTop)) > 100, "next() scrolled the stage");
    await page.evaluate(() => { document.querySelector(".stage").scrollTop = 0; }); await settle(900);
    check((await idx()) === 0, `scrolling back to the top makes the first slide current (got ${await idx()})`);
    await page.mouse.click(380, 600); await settle();
    check((await idx()) === 0, "a tap does not navigate in the scroll engine");
  } else if (engine === "terminal") {
    await page.evaluate(() => window.gitstalgia.player.next()); await settle(900);
    await page.evaluate(() => window.gitstalgia.player.next()); await settle(900);
    let blocks = await page.evaluate(() => document.querySelectorAll(".stage .block").length);
    check(blocks === 3, `three prompt blocks after two next() (got ${blocks})`);
    check(await page.evaluate(() => document.querySelector(".stage .block:last-child .cmd").textContent.endsWith("footprint")), "last prompt names the slide");
    await page.evaluate(() => window.gitstalgia.player.prev()); await settle();
    blocks = await page.evaluate(() => document.querySelectorAll(".stage .block").length);
    check(blocks === 2, `prev() removes the last block (got ${blocks})`);
  } else if (engine === "windows") {
    await page.evaluate(() => window.gitstalgia.player.next()); await settle();
    let wins = await page.evaluate(() => document.querySelectorAll(".stage .win").length);
    check(wins === 2, `two windows after next() (got ${wins})`);
    check(await page.evaluate(() => document.querySelector(".win:not(.behind) .t").textContent.includes("2")), "top window title shows the slide number");
    await page.locator(".win:not(.behind) .x").click(); await settle();
    wins = await page.evaluate(() => document.querySelectorAll(".stage .win").length);
    check(wins === 1 && (await idx()) === 0, `closing the top window goes back (wins ${wins}, i ${await idx()})`);
    await page.evaluate(() => window.gitstalgia.player.goId("number")); await settle();
    const label = await page.evaluate(() => [...document.querySelectorAll(".taskbar .tasks button")].pop()?.textContent);
    const shown = await page.evaluate(() => document.querySelector(".win:not(.behind) .eyebrow")?.textContent);
    check(label && shown && shown.startsWith(label), `taskbar label matches the window (${JSON.stringify(label)} vs ${JSON.stringify(shown)})`);
  }

  // 4. Walk every slide of both decks: no errors, no horizontal overflow.
  for (const [hash, deck] of [[`#me=${encodeURIComponent(firstName)}&s=0`, "me"], ["#repo&s=0", "repo"]]) {
    await page.evaluate(h => { location.hash = h; }, hash); await settle();
    const n = await page.evaluate(() => window.gitstalgia.player.deck.length);
    for (let i = 1; i < n; i++) { await page.evaluate(() => window.gitstalgia.player.next()); await page.waitForTimeout(engine === "terminal" ? 500 : 250); await noWideOverflow(`${deck} slide ${i}`); }
    check((await idx()) === n - 1, `${deck}: next() reaches the last slide (${await idx()} of ${n - 1})`);
  }

  // 4b. Scrolling pages: on a short viewport (slides taller than the screen) every slide must still reveal.
  if (engine === "scroll") {
    await page.setViewportSize({ width: 430, height: 420 });
    await page.evaluate(h => { location.hash = h; }, `#me=${encodeURIComponent(firstName)}&s=0`); await settle();
    const n = await page.evaluate(() => window.gitstalgia.player.deck.length);
    for (let i = 1; i < n; i++) {
      await page.evaluate(() => window.gitstalgia.player.next()); await settle(500);
      const r = await page.evaluate(() => { const p = window.gitstalgia.player, node = p.nodes[p.i], eb = node.querySelector(".eyebrow, .hero"); return { i: p.i, seen: node.classList.contains("seen"), opacity: eb ? getComputedStyle(eb).opacity : "1" }; });
      check(r.i === i && r.seen && r.opacity !== "0", `short viewport: slide ${i} is current and revealed (${JSON.stringify(r)})`);
    }
    await page.setViewportSize({ width: 430, height: 932 });
  }

  // 5. Share slide buttons are reachable and act; the PNG painter draws something.
  await page.evaluate(h => { location.hash = h; }, `#me=${encodeURIComponent(firstName)}&s=0`); await settle();
  await page.evaluate(() => window.gitstalgia.player.goId("share"));
  await settle(900);
  const copyBtn = await btn("share.copy");
  await copyBtn.scrollIntoViewIfNeeded();
  const box = await copyBtn.boundingBox();
  const under = await page.evaluate(([x, y]) => document.elementFromPoint(x, y)?.closest("button")?.textContent?.trim(), [box.x + box.width / 2, box.y + box.height / 2]);
  check(under === await T("share.copy"), `element under the Copy button is the button (got ${JSON.stringify(under)})`);
  await copyBtn.click();
  await page.waitForTimeout(300);
  check((await slideId()) === "share", "clicking Copy text does not navigate");
  check(await page.locator(".toast.show").count() === 1, "Copy text shows a toast");
  const colors = await page.evaluate(() => {
    const c = window.gitstalgia.renderShareCanvas(window.gitstalgia.player.person);
    const d = c.getContext("2d").getImageData(0, 0, c.width, c.height).data, seen = new Set();
    for (let i = 0; i < d.length; i += 4 * 97) seen.add((d[i] >> 4) + "," + (d[i + 1] >> 4) + "," + (d[i + 2] >> 4));
    return seen.size;
  });
  check(colors >= 4, `share PNG has some content (${colors} colour buckets)`);
  await (await btn("share.other")).click();
  await settle();
  check((await slideId()) === "picker", `"${await T("share.other")}" returns to the picker`);

  // 5b. With a mouse (pointer: fine) the picker input takes focus when the picker is shown, in every engine.
  if (await page.evaluate(() => matchMedia("(pointer:fine)").matches)) {
    await page.evaluate(() => { location.hash = "#pick"; }); await settle(900);
    check((await page.evaluate(() => document.activeElement?.id)) === "who", `picker input is focused after showing the picker (active: ${await page.evaluate(() => document.activeElement?.tagName)})`);
  }

  // 6. Keyboard: Space on a focused button activates it, not the slide.
  await page.evaluate(() => { location.hash = "#repo&s=0"; });
  await settle();
  await (await btn("cover.find")).focus();
  await page.keyboard.press("Space");
  await settle();
  check((await slideId()) === "picker", `Space on a focused button activates the button (got ${await slideId()})`);

  // 7. Hash edge cases do not blank the page.
  await page.goto(url + "#me=100%"); await settle();
  check((await page.evaluate(() => document.querySelectorAll(".stage .slide").length)) >= 1 && (await slideId()) !== undefined, "malformed hash still renders");

  await page.context().close();
  if (failures.length) { failed++; console.error(`SMOKE FAILED (${theme}/${engine}: ${file})\n - ` + failures.join("\n - ")); }
  else console.log(`smoke ok (${theme}/${engine}): buttons, picker, navigation, both decks, share, keyboard, hash`);
}
await browser.close();
process.exit(failed ? 1 : 0);
