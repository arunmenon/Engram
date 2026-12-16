// Chrome replay of sanitized Spanner evidence. Only scripted comparisons reach the API.
const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const {
  records,
} = require("../../../docs/review/slice-3-spanner-036e88c0.json");

async function check(page, tenant, pack) {
  page.setDefaultTimeout(10000);
  const button = (name) => page.getByRole("button", { name });
  await page.goto("http://127.0.0.1:5174/workbench.html");
  await page
    .getByLabel("Operator access token")
    .fill(process.env.ENGRAM_WORKBENCH_TOKEN);
  await button("Open workspace").click();
  await button("Prompt library").click();
  if (pack !== "pdlc")
    await page
      .getByRole("combobox", { name: "Tenant", exact: true })
      .selectOption(tenant);
  await button(/Understand a question/).click();
  await page
    .getByLabel(/Guidance for this step/)
    .fill("Prefer explicit evidence");
  await button("Save draft").click();
  const { report } = records.find(
    (r) => r.pack === pack && r.report.mode === "openai",
  );
  await page.route("**/admin/prompts/" + tenant + "/compare", async (route) => {
    assert.equal(route.request().postDataJSON().openai_calls, 0);
    const response = await route.fetch();
    const record = await response.json();
    record.comparison.report = {
      ...report,
      mode: "simulated",
      approval_eligible: false,
    };
    await route.fulfill({ response, json: record });
  });
  await button("Compare draft 1").click();
  await page.getByText(/Simulated responses/).waitFor();
  const warning = page.getByText(/Decision IDs depend on the exact statement/);
  if (pack === "pdlc") {
    await warning.first().waitFor({ timeout: 3000 });
    assert.equal(await warning.count(), 3);
    assert.equal(
      await page
        .getByText(/The sample did not expect this APPLIES_TO link/)
        .count(),
      3,
    );
    assert.equal(
      await page.getByText(/Unexpected · Decision:.* APPLIES_TO /).count(),
      3,
    );
    assert.equal(
      await page.getByText(/Retrieval matched the expected events/).count(),
      3,
    );
  } else assert.equal(await warning.count(), 0);
  console.log(pack, "replay passed");
}
(async () => {
  const browser = await chromium.launch({ channel: "chrome" });
  try {
    await check(await browser.newPage(), "demo-delivery", "pdlc");
    await check(await browser.newPage(), "demo-purchasing", "procurement_ops");
  } finally {
    await browser.close();
  }
})();
