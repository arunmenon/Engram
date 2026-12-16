// Two tabs, one fresh local --fixture-prompts workspace. No comparisons.
const { chromium } = require("playwright");
const assert = require("node:assert/strict");
async function check(browser) {
  const context = await browser.newContext();
  const open = async () => {
    const p = await context.newPage();
    p.setDefaultTimeout(7000);
    await p.goto("http://127.0.0.1:5174/workbench.html");
    await p
      .getByLabel("Operator access token")
      .fill(process.env.ENGRAM_WORKBENCH_TOKEN);
    await p.getByRole("button", { name: "Open workspace" }).click();
    await p.getByRole("button", { name: "Prompt library" }).click();
    return p;
  };
  const a = await open();
  const b = await open();
  const button = (page, name) =>
    page.getByRole("button", { name, exact: true });
  const click = (name) => button(a, name).click();
  const field = a.getByRole("dialog").getByRole("textbox");
  const pending = "Keep the original weekday.";
  const newer = "Save proposals as decisions.";
  await click("No, fix it");
  await click("It saved the wrong details");
  await field.fill(pending);
  await click("Review rule");
  await click("Exit");
  await button(b, "Advanced").click();
  await b.getByLabel(/Guidance for this step/).fill(newer);
  await button(b, "Save draft").click();
  await b
    .getByText(/Saved draft 1/)
    .first()
    .waitFor();
  await click("Prompt library");
  await a.getByText(pending, { exact: true }).waitFor();
  await a.getByText(newer, { exact: true }).waitFor();
  await click("Back");
  await click("It was not a decision yet");
  assert.equal(await a.getByText("Unknown").count(), 2);
  await click("Back");
  await click("It saved the wrong details");
  await click("Back");
  await click("Something else");
  await click("Back");
  await click("Back");
  await click("Resume your rule");
  assert.equal(await field.inputValue(), pending);
  await click("Review rule");
  await click("Save draft");
  await a.getByText("Saved, not live yet").waitFor();
  await click("Advanced");
  assert.equal(
    await a.getByLabel(/Guidance for this step/).inputValue(),
    newer + "\n" + pending,
  );
  console.log("Two-tab recovery, combined rule and resume passed");
}
(async () => {
  const browser = await chromium.launch({ channel: "chrome" });
  try {
    await check(browser);
  } finally {
    await browser.close();
  }
})();
