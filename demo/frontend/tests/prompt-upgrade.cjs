// Run with Playwright, Chrome and a fresh local --fixture-prompts Workbench.
const { chromium } = require("playwright");
const assert = require("node:assert/strict");

async function check(page, tenant) {
  await page.setViewportSize({ width: 640, height: 800 });
  page.setDefaultTimeout(20000);
  const button = (name) => page.getByRole("button", { name });
  const guidance = page.getByLabel(/Guidance for this step/);
  const path = "**/admin/prompts/" + tenant;
  await page.goto("http://127.0.0.1:5174/workbench.html");
  await page
    .getByLabel("Operator access token")
    .fill(process.env.ENGRAM_WORKBENCH_TOKEN);
  await button("Open workspace").click();
  await page.route(path, async (route) => {
    const response = await route.fetch();
    const record = await response.json();
    record.stale = true;
    record.steps = [
      {
        step: "extraction",
        pack: "retired_pack",
        guidance: "Old extraction",
        examples: [],
        terminology: [],
      },
      {
        step: "intent",
        pack: null,
        guidance: "Keep this edit",
        examples: [""],
        terminology: [],
      },
    ];
    await route.fulfill({ response, json: record });
  });
  await button("Prompt library").click();
  await button("Advanced").click();
  const chooseTenant = async () => {
    await page
      .getByRole("combobox", { name: "Tenant", exact: true })
      .selectOption(tenant);
  };
  if (tenant === "demo-purchasing") await chooseTenant();
  const remove = button(/Remove.*retired_pack/);
  await remove.waitFor({ timeout: 4000 });
  await page.unroute(path);
  assert(await button("Save draft").isDisabled());
  await remove.focus();
  await page.keyboard.press("Enter");
  const selected = page
    .getByRole("navigation", { name: "Prompt steps" })
    .getByRole("button", { pressed: true });
  assert(
    await selected.evaluate((el) => el === document.activeElement),
    "focus returns to selected prompt",
  );
  await page
    .getByRole("status")
    .filter({ hasText: /Removed .*retired_pack/ })
    .waitFor({ timeout: 3000 });
  await button("Save draft").click();
  const problem = page.getByText(/Complete example 1/);
  await problem.waitFor({ timeout: 3000 });
  assert(
    await problem.evaluate((el) => document.activeElement === el.parentElement),
    "validation receives focus",
  );
  await button("Remove example 1").click();
  await button("Save draft").click();
  await page
    .getByText(/Saved draft 1/)
    .first()
    .waitFor();
  await button("Close").click();
  await button("Prompt library").click();
  await button("Advanced").click();
  if (tenant === "demo-purchasing") await chooseTenant();
  await button(/Understand a question/).click();
  assert.equal(await guidance.inputValue(), "Keep this edit");
  assert.equal(await remove.count(), 0);
  console.log(
    "Removed unavailable scope, saved and reloaded retained guidance.",
  );
}
(async () => {
  const browser = await chromium.launch({ channel: "chrome" });
  try {
    for (const tenant of ["demo-delivery", "demo-purchasing"])
      await check(await browser.newPage(), tenant);
  } finally {
    await browser.close();
  }
})();
