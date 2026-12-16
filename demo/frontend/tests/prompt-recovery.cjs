// Run with Playwright, Chrome and a fresh local --fixture-prompts Workbench.
const { chromium } = require("playwright");
const assert = require("node:assert/strict");

async function check(page) {
  page.setDefaultTimeout(6000);
  const button = (name) => page.getByRole("button", { name });
  const guidance = page.getByLabel(/Guidance for this step/);
  const path = "**/admin/prompts/demo-delivery";
  await page.goto("http://127.0.0.1:5174/workbench.html");
  await page
    .getByLabel("Operator access token")
    .fill(process.env.ENGRAM_WORKBENCH_TOKEN);
  await button("Open workspace").click();
  await button("Prompt library").click();
  await button("Advanced").click();
  assert.equal(await page.locator('.pl-body [role="status"]:empty').count(), 0);
  await guidance.fill("Never record any decision at all.");
  await button("Close").click();
  await page.route(path, async (route) => {
    const response = await route.fetch();
    await route.fulfill({
      response,
      json: { ...(await response.json()), base: "changed" },
    });
  });
  await button("Prompt library").click();
  await button("Advanced").click();
  await button("Keep my edits").waitFor();
  await page.unroute(path);
  assert.equal(
    await guidance.inputValue(),
    "Never record any decision at all.",
  );
  await button("Close").click();
  await button("Prompt library").click();
  await button("Advanced").click();
  assert.equal(
    await guidance.inputValue(),
    "Never record any decision at all.",
  );
  await button("Save draft").click();
  const compare = button("Compare draft 1");
  await compare.click();
  const limitation = page.getByText(
    "This test cannot show the effect of your instruction",
  );
  await limitation.first().waitFor();
  if (process.env.SCREENSHOT_DIR) {
    for (const width of [390, 1440]) {
      await page.setViewportSize({ width, height: 1000 });
      await limitation
        .first()
        .evaluate((el) => el.scrollIntoView({ block: "center" }));
      await page.screenshot({
        path: process.env.SCREENSHOT_DIR + "/0-scripted-" + width + ".png",
      });
    }
  }
  assert.equal(
    await page
      .getByRole("dialog")
      .getByText(/passed/i)
      .count(),
    0,
  );
  await button("Close").click();
  await page.route(path, async (route) => {
    const response = await route.fetch();
    const record = await response.json();
    const draft = record.comparison.report.arms[2];
    draft.checks_passed = false;
    draft.issues = [{ code: "dispatch_missing", step: "intent", pack: null }];
    draft.dispatches = draft.dispatches.filter((d) => d.step !== "intent");
    for (const row of draft.outcomes) row.dispatched = false;
    await route.fulfill({ response, json: record });
  });
  await button("Prompt library").click();
  await button("Advanced").click();
  await page.getByText("intent · dispatch missing").waitFor();
  const candidate = page
    .getByRole("article")
    .filter({ hasText: "dispatch missing" });
  assert.equal(await candidate.getByText(/scripted response/).count(), 0);
  await candidate.getByText("intent · call unverified").waitFor();
  await page.unroute(path);
  await button("Close").click();
  await button("Prompt library").click();
  await button("Advanced").click();
  await limitation.first().waitFor();
  let release;
  const pause = new Promise((resolve) => {
    release = resolve;
  });
  await page.route(path + "/compare", async (route) => {
    await pause;
    await route.fulfill({ status: 409, json: { detail: "Interrupted" } });
  });
  await page.route(path, async (route) => {
    const response = await route.fetch();
    const record = await response.json();
    record.comparison = {
      status: "interrupted",
      revision: 1,
      id: "simulated",
      progress: {},
    };
    await route.fulfill({ response, json: record });
  });
  await compare.click();
  await page.getByText(/Checking sandbox runs/).waitFor();
  assert.equal(await limitation.count(), 0);
  release();
  await button(/Reviewed.*start fresh/).waitFor();
  assert.equal(await limitation.count(), 0);
  console.log(
    "Recovered edits after simulated drift. No stale pass during or after simulated interruption.",
  );
}
(async () => {
  const browser = await chromium.launch({ channel: "chrome" });
  try {
    await check(await browser.newPage());
  } finally {
    await browser.close();
  }
})();
