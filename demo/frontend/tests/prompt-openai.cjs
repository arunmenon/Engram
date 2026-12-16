// Fresh --fixture-prompts --openai-prompts server and Chrome. Paid execution is opt-in.
const { chromium } = require("playwright");
const assert = require("node:assert/strict");

async function check(page) {
  const button = (name) => page.getByRole("button", { name });
  const requests = [];
  page.on("request", (r) => {
    if (r.url().endsWith("/compare")) requests.push(r.postDataJSON());
  });
  await page.goto("http://127.0.0.1:5174/workbench.html");
  await page
    .getByLabel("Operator access token")
    .fill(process.env.ENGRAM_WORKBENCH_TOKEN);
  await button("Open workspace").click();
  await button("Prompt library").click();
  await button("Advanced").click();
  await button(/Run OpenAI · up to 9 paid calls/).waitFor();
  await page
    .getByRole("combobox", { name: "Tenant", exact: true })
    .selectOption("demo-purchasing");
  const run = button(/Run OpenAI · up to 6 paid calls/);
  await run.waitFor();
  await page
    .getByLabel(/Guidance for this step/)
    .fill("Pay particular attention to questions about supplier records.");
  await button("Save draft").click();
  const confirm = async (accept) => {
    const dialog = page.waitForEvent("dialog");
    const click = run.click();
    const prompt = await dialog;
    assert.match(prompt.message(), /6 paid calls to gpt-5.2-2025-12-11/);
    if (accept) await prompt.accept();
    else await prompt.dismiss();
    await click;
  };
  await confirm(false);
  assert.equal(requests.length, 0);
  console.log("Cancelled with zero requests");
  if (!process.argv.includes("--run-openai")) {
    // Intercept a scripted result to exercise partial evidence without a paid call.
    await page.route(
      "**/admin/prompts/demo-purchasing/compare",
      async (route) => {
        assert.equal(route.request().postDataJSON().openai_calls, 0);
        const response = await route.fetch();
        const data = await response.json();
        const report = data.comparison.report;
        Object.assign(report, {
          mode: "simulated-openai",
          baseline_comparable: false,
          baseline_variance: null,
          output_changes: [],
        });
        for (const [index, arm] of report.arms.entries()) {
          Object.assign(arm, {
            attempted: 2,
            verified: index === 0 ? 1 : 0,
            checks_passed: false,
            issues: [{ step: "provider", code: "unverified_completion" }],
          });
          arm.outcomes.forEach((row) => (row.dispatched = false));
        }
        await route.fulfill({ response, json: data });
      },
    );
    await button(/Compare draft 1/).click();
    await page.getByText(/Baseline comparison unavailable/).waitFor();
    assert.equal(
      await page
        .getByText(/Both baseline runs agreed|Different baseline responses/)
        .count(),
      0,
    );
    await page.getByText(/2 attempted · 1 verified/).waitFor();
    assert.equal(await page.getByText(/2 attempted · 0 verified/).count(), 2);
    console.log("Incomplete controls displayed without an agreement claim");
    return;
  }
  await confirm(true);
  await page.getByText(/OpenAI comparison · gpt/).waitFor({ timeout: 570000 });
  assert.equal(requests.length, 1);
  assert.equal(requests[0].openai_calls, 6);
  assert.equal(await page.getByText("Sample checks passed").count(), 3);
  await page.getByText(/Repeat control and report/).click();
  assert.equal(await page.getByText("intent · OpenAI response").count(), 3);
  assert.equal(await page.getByText("hyde · OpenAI response").count(), 3);
  console.log("Three passing arms with two responses each");
  if (process.env.SCREENSHOT_DIR) {
    for (const width of [1280, 430]) {
      await page.setViewportSize({ width, height: 850 });
      await page
        .getByText(/OpenAI comparison · gpt/)
        .evaluate((el) => el.scrollIntoView({ block: "center" }));
      await page.screenshot({
        path: process.env.SCREENSHOT_DIR + "/oa-" + width + ".png",
      });
    }
  }
}

(async () => {
  const browser = await chromium.launch({ channel: "chrome" });
  try {
    await check(await browser.newPage());
  } finally {
    await browser.close();
  }
})();
