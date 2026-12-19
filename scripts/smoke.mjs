// Interaction smoke test for a generated gitstalgia page, with animations ON.
//   node scripts/smoke.mjs <file.html>
// Drives the page the way a person would (real clicks and typing, no hash
// navigation) and exits non-zero on the first failure.
import { chromium } from "playwright";
import { resolve } from "node:path";

const file = process.argv[2];
if (!file) { console.error("usage: smoke.mjs <file.html>"); process.exit(2); }
const url = "file://" + resolve(file);
const browser = await chromium.launch();
const page = await (await browser.newContext({ viewport: { width: 430, height: 932 }, hasTouch: true })).newPage();
const failures = [];
page.on("pageerror", e => failures.push("pageerror: " + e.message));
const check = (cond, msg) => { if (!cond) failures.push(msg); };
const slideId = () => page.evaluate(() => window.gitstalgia.player.deck[window.gitstalgia.player.i].id);
const stageCount = () => page.evaluate(() => document.querySelectorAll(".stage .slide").length);
const settle = () => page.waitForTimeout(450);

await page.goto(url);
await settle();
check((await slideId()) === "cover", "starts on cover");

// 1. In-slide buttons must receive clicks.
await page.getByRole("button", { name: "Find my chapter" }).click();
await settle();
check((await slideId()) === "picker", `"Find my chapter" opens the picker (got ${await slideId()})`);

// 2. Picker: typing filters, clicking a name opens that chapter.
const firstName = await page.evaluate(() => window.gitstalgia.data.people[0].name);
await page.fill("#who", firstName.slice(0, 4));
await settle();
check((await slideId()) === "picker", "typing in the picker does not navigate");
await page.locator(".picker li button").first().click();
await settle();
check((await slideId()) === "hello", `picking a name opens the personal chapter (got ${await slideId()})`);
check(decodeURIComponent(await page.evaluate(() => location.hash)).includes(firstName), "hash carries the person");

// 3. Tap right side advances, tap left side goes back.
await page.mouse.click(380, 600); await settle();
check((await slideId()) === "number", "tap on right two-thirds advances");
await page.mouse.click(40, 600); await settle();
check((await slideId()) === "hello", "tap on left third goes back");

// 4. Rapid taps never leave slides stacked.
for (let i = 0; i < 6; i++) { await page.mouse.click(380, 600); await page.waitForTimeout(120); }
await page.waitForTimeout(700);
check((await stageCount()) === 1, `one slide on stage after rapid taps (got ${await stageCount()})`);

// 5. Share slide buttons are reachable and act.
await page.evaluate(() => window.gitstalgia.player.goId("share"));
await settle();
const copyBtn = page.getByRole("button", { name: "Copy text" });
const box = await copyBtn.boundingBox();
const under = await page.evaluate(([x, y]) => document.elementFromPoint(x, y)?.textContent?.trim(), [box.x + box.width / 2, box.y + box.height / 2]);
check(under === "Copy text", `element under the Copy button is the button (got ${JSON.stringify(under)})`);
await copyBtn.click();
await page.waitForTimeout(300);
check((await slideId()) === "share", "clicking Copy text does not navigate");
check(await page.locator(".toast.show").count() === 1, "Copy text shows a toast");
await page.getByRole("button", { name: "Someone else?" }).click();
await settle();
check((await slideId()) === "picker", "\"Someone else?\" returns to the picker");

// 6. Keyboard: Space on a focused button activates it, not the slide.
await page.evaluate(() => { location.hash = "#repo&s=0"; });
await settle();
await page.getByRole("button", { name: "Find my chapter" }).focus();
await page.keyboard.press("Space");
await settle();
check((await slideId()) === "picker", `Space on a focused button activates the button (got ${await slideId()})`);

// 7. Hash edge cases do not blank the page.
await page.goto(url + "#me=100%"); await settle();
check((await stageCount()) >= 1 && (await slideId()) !== undefined, "malformed hash still renders");

await browser.close();
if (failures.length) { console.error("SMOKE FAILED\n - " + failures.join("\n - ")); process.exit(1); }
console.log("smoke ok: buttons, picker, taps, rapid taps, share, keyboard, hash");
