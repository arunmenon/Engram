// The repeat arm includes one injected expected link. Requires a fresh fixture database. Chrome replay of sanitized Spanner evidence. Only scripted comparisons reach the API.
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
  await button("Advanced").click();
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
  if (pack === "pdlc") {
    // Simulate the new reason on the separate guidance trial's empty graph result.
    const trial = require("../../../docs/review/slice-3-guidance-d975e637.json");
    const candidate = trial.records.find((r) => r.report.mode === "openai")
      .report.arms[2];
    candidate.outcomes[0].reason = "no_proposals";
    report.arms[2] = candidate;
    // A changed ID alone can make an expected relationship appear unexpected.
    const repeat = report.arms[1];
    const oldId = repeat.missing.find((id) => !id.includes(" "));
    repeat.missing.push(oldId + " APPLIES_TO DesignElement:refunds|retry|1");
  }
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
  assert.equal(
    await page.getByText("Review differences", { exact: true }).count(),
    pack === "pdlc" ? 3 : 0,
  );
  for (const arm of report.arms) {
    const title = {
      baseline: "Configured",
      repeat: "Repeat control",
      candidate: "Draft",
    }[arm.name];
    const card = page.locator("article").filter({
      has: page
        .locator("h4")
        .filter({ hasText: new RegExp("^" + title + "$") }),
    });
    assert.equal(await card.count(), 1);
    for (const [label, ids] of [
      ["Missing", arm.missing],
      ["Unexpected", arm.unexpected],
    ]) {
      for (const id of ids)
        assert(
          (await card.getByText(label + " · " + id, { exact: true }).count()) >
            0,
        );
    }
  }
  const warning = page.getByText(/Decision IDs depend on the exact statement/);
  if (pack === "pdlc") {
    await warning.first().waitFor({ timeout: 3000 });
    assert.equal(await warning.count(), 2);
    assert.equal(
      await page.getByText(/Extraction returned no proposals/).count(),
      1,
    );
    assert.equal(
      await page
        .getByText(/The sample did not expect this APPLIES_TO link/)
        .count(),
      1,
    );
    assert.equal(
      await page.getByText(/Unexpected · Decision:.* APPLIES_TO /).count(),
      2,
    );
    assert.equal(
      await page.getByText(/Retrieval matched the expected events/).count(),
      2,
    );
  } else {
    assert.equal(await warning.count(), 0);
    assert.equal(
      await page.getByText(/Extraction returned no proposals/).count(),
      0,
    );
    assert.equal(
      await page
        .getByText(
          /The sample did not expect|Retrieval matched the expected events/,
        )
        .count(),
      0,
    );
  }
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
