// Run in the task's pinned Playwright container; no desktop browser or GPU.
const { chromium, webkit } = require("playwright-core");
const fs = require("node:fs");
const assert = require("node:assert/strict");
const url = process.env.PAIR_URL;
const output = process.env.CHECK_OUTPUT || "/data/browser/reply-verification.json";
const answers = "1B 2B 3B 4= 5A 6= 7B 8A";

(async () => {
  const results = [];
  for (const [name, engine] of Object.entries({ chromium, webkit })) {
    const browser = await engine.launch({ headless: true });
    try {
      for (const width of [390, 320]) {
        const context = await browser.newContext({
          viewport: { width, height: 844 }, isMobile: true, hasTouch: true,
        });
        try {
          const page = await context.newPage();
          const errors = [];
          page.on("pageerror", (e) => errors.push(e.message));
          await page.goto(url);
          const reply = page.locator("#reply");
          assert.equal(await reply.isEditable(), true);
          assert.equal(await page.locator(".tie").count(), 8);
          assert.equal(await page.locator("#copy").isDisabled(), true);
          await reply.pressSequentially(answers);
          assert.equal(await reply.inputValue(), answers); // No cursor-resetting rewrite.
          assert.equal(await page.locator("#copy").isEnabled(), true);
          assert.equal(await page.locator('.tie[aria-pressed="true"]').count(), 2);
          await page.reload();
          assert.equal(await reply.inputValue(), answers);
          await reply.fill("");
          await reply.focus();
          await page.keyboard.insertText(answers); // Direct text entry / IME path.
          assert.equal(await reply.inputValue(), answers);
          assert.equal(await page.locator("#copy").isEnabled(), true);
          await reply.fill("1B 1A 3B 4= 5A 6= 7B 8A");
          assert.equal(await page.locator("#copy").isDisabled(), true);
          await reply.fill(answers);
          await page.locator('[data-pair="4"][data-answer="A"]').click();
          assert.equal(await reply.inputValue(), answers.replace("4=", "4A"));
          await page.locator('[data-pair="4"][data-answer="="]').click();
          assert.equal(await reply.inputValue(), answers);
          await page.evaluate(() => Object.defineProperty(navigator, "clipboard", {
            configurable: true, value: { writeText: async () => { throw Error("Denied"); } },
          }));
          await page.locator("#copy").click();
          await page.waitForFunction(() => document.querySelector("#status").textContent.includes("Select and copy"));
          const selected = await reply.evaluate((e) => e.selectionEnd - e.selectionStart);
          assert.equal(selected, answers.length);
          for (const image of await page.locator("img").all()) {
            await image.scrollIntoViewIfNeeded();
          }
          await page.waitForFunction(() => [...document.images].every((i) => i.complete && i.naturalWidth));
          assert.equal(await page.locator("img").count(), 16);
          assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth), false);
          assert.equal(await page.locator(".tie").evaluateAll((buttons) => buttons.every((b) => b.getBoundingClientRect().height >= 44)), true);
          await page.evaluate(() => scrollTo(0, 0));
          await page.screenshot({ path: `/data/browser/reply-${name}-${width}.png`, fullPage: true });
          assert.deepEqual(errors, []);
          results.push({ engine: name, width, typing: true, directEntry: true, ties: true,
            persistence: true, duplicateRejected: true, buttonSync: true,
            clipboardDeniedFallback: true, images: 16, overflow: false, errors });
        } finally { await context.close(); }
      }
      const context = await browser.newContext();
      try {
        await context.addInitScript(() => Object.defineProperty(window, "localStorage", {
          get() { throw Error("Storage disabled"); },
        }));
        const page = await context.newPage();
        await page.goto(url);
        await page.locator("#reply").fill(answers);
        assert.equal(await page.locator("#copy").isEnabled(), true);
        results.push({ engine: name, storageDisabledEntry: true });
      } finally { await context.close(); }
    } finally { await browser.close(); }
  }
  fs.writeFileSync(output, JSON.stringify({ url, results }, null, 2));
  console.log(JSON.stringify(results));
})().catch((error) => { console.error(error); process.exitCode = 1; });
