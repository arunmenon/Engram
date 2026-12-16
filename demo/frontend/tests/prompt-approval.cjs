// Run with Playwright, Chrome and a fresh local --fixture-prompts Workbench.
const { chromium } = require("playwright");
const assert = require("node:assert/strict");

async function check(page) {
  page.setDefaultTimeout(20000);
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

  await button(/Understand a question.*Sandbox only/).click();
  await page.getByText(/Search questions stay inside Engram/).waitFor();
  await button(/Expand a search.*Sandbox only/).click();
  await page.getByText(/Search questions stay inside Engram/).waitFor();
  await button(/Extract facts/).click();

  // Synthetic reviewer UI only. No approval requests reach the server.
  await guidance.fill("Review synthetic guidance");
  await button("Save draft").click();
  let approval = null,
    valid = false,
    downloads = 0;
  page.on("download", () => downloads++);
  const pack = {
    approved_by: "reviewer",
    approved_at: "today",
    handoff_digest: "synthetic",
  };
  async function simulate(route) {
    const response = await route.fetch();
    const record = await response.json();
    await route.fulfill({
      response,
      json: { ...record, author: "author", can_approve: true, approval },
    });
  }
  await page.route(path, simulate);
  await page.route(path + "/compare", simulate);
  await page.route(path + "/approve", (route) => {
    approval = pack;
    return route.fulfill({ json: pack });
  });
  await page.route(path + "/handoff", (route) => route.fulfill({ json: pack }));
  await page.route(path + "/handoff/verify", (route) =>
    route.fulfill({ json: { valid } }),
  );
  await button("Compare draft 1").click();
  const approve = button(/Approve draft 1/);
  await approve.click();
  assert.equal(approval, null);
  await page.getByRole("checkbox", { name: /I reviewed this draft/ }).check();
  await guidance.fill("Unsaved");
  assert(await approve.isDisabled());
  await guidance.fill("Review synthetic guidance");
  await approve.focus();
  await page.keyboard.press("Enter");
  const status = page.getByText(/Approved by reviewer/);
  await status.waitFor();
  await page
    .locator('dialog [role="status"]:focus')
    .filter({ hasText: "Approved by reviewer" })
    .waitFor({ timeout: 3000 });
  const download = button("Verify and download handoff");
  await download.click();
  await page
    .getByText(/Verification failed/)
    .first()
    .waitFor();
  await page
    .locator('dialog :focus > [role="alert"]')
    .filter({ hasText: /Verification failed/ })
    .waitFor({ timeout: 3000 });
  assert.equal(downloads, 0);
  valid = true;
  const pending = page.waitForEvent("download");
  await download.click();
  const file = await pending;
  assert.deepEqual(
    JSON.parse(
      await require("node:fs/promises").readFile(await file.path(), "utf8"),
    ),
    pack,
  );
  assert.equal(downloads, 1);
  await page.getByText(/Verified handoff download requested/).waitFor();
  console.log("Synthetic approval and verified download passed.");
}
(async () => {
  const browser = await chromium.launch({ channel: "chrome" });
  try {
    await check(await browser.newPage());
  } finally {
    await browser.close();
  }
})();
