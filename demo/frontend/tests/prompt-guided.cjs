// Chrome, a fresh --fixture-prompts database and no model credentials.
const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const rule = "Save a decision only when it was approved.";
const draft = "**/admin/prompts/demo-delivery/draft";
async function check(page) {
  page.setDefaultTimeout(12000);
  const dialog = page.getByRole("dialog");
  const button = (name) => page.getByRole("button", { name, exact: true });
  const field = dialog.getByRole("textbox");
  const tenant = dialog.getByRole("combobox", { name: "Tenant", exact: true });
  const posts = [];
  page.on("request", (r) => {
    if (r.method() === "POST" && r.url().includes("/prompts/"))
      posts.push(r.url().split("/").pop());
  });
  async function press(name) {
    const target = button(name);
    await target.waitFor();
    for (let i = 0; i < 25; i++) {
      if (await target.evaluate((el) => el === document.activeElement)) {
        await page.keyboard.press("Enter");
        return;
      }
      await page.keyboard.press("Tab");
    }
    throw Error("Keyboard cannot reach " + name);
  }
  async function screen(name, shot) {
    const title = dialog.getByRole("heading", { name, exact: true });
    await title.waitFor();
    await page.waitForFunction(
      (text) => document.activeElement.textContent === text,
      name,
    );
    assert.doesNotMatch(
      await dialog.innerText(),
      /\b(entity|schema|engine|inherited|configured|hyde|fingerprint)\b/i,
    );
    for (const [width, height] of [
      [390, 844],
      [1440, 900],
    ]) {
      await page.setViewportSize({ width, height });
      assert(
        await dialog.evaluate((el) => el.scrollWidth <= el.clientWidth + 1),
        "overflow " + name,
      );
      if (shot && process.env.SCREENSHOT_DIR) {
        const full = await dialog.evaluate((el) => el.scrollHeight);
        if (full > height * 0.93)
          await page.setViewportSize({
            width,
            height: Math.ceil(full / 0.93) + 8,
          });
        await dialog.evaluate((el) => (el.scrollTop = 0));
        await page.screenshot({
          path: process.env.SCREENSHOT_DIR + "/" + shot + "-" + width + ".png",
        });
      }
    }
  }
  async function login() {
    await page
      .getByLabel("Operator access token")
      .fill(process.env.ENGRAM_WORKBENCH_TOKEN);
    await button("Open workspace").click();
    await button("Prompt library").click();
  }
  await page.goto("http://127.0.0.1:5174/workbench.html");
  await login();
  await screen("Did Engram get this right?", "1-look");
  await press("No, fix it");
  await screen("What went wrong?", "2-fix");
  await press("It was not a decision yet");
  await screen("Review your rule", "3-check");
  await dialog
    .getByText("Example only. Engram has not run this rule.")
    .waitFor();
  assert.equal(await dialog.getByText(rule).count(), 1);
  assert.equal(await dialog.getByText(/Not saved$/).count(), 1);
  await press("Change the rule");
  await screen("Say it in your own words", "4-edit");
  await press("Back");
  await press("Back");
  await press("It saved the wrong details");
  await screen("Which details should change?", "7-details");
  const text = "Keep the original day of the week.";
  await field.fill(text);
  await press("Back");
  await press("Something else");
  await screen("What should Engram do differently?", "8-other");
  await field.fill("Include only final changes.");
  await press("Review rule");
  await screen("Review your rule", "5-custom");
  assert.equal(await dialog.getByText("Unknown").count(), 2);
  await press("Back");
  await press("It saved the wrong details");
  assert.equal(await field.inputValue(), text);
  await press("Exit");
  await button("Prompt library").click();
  assert.equal(await field.inputValue(), text);
  await tenant.selectOption("demo-purchasing");
  await dialog.getByText(/does not use the decision example/).waitFor();
  assert(!(await dialog.innerText()).includes(text));
  await tenant.selectOption("demo-delivery");
  assert.equal(await field.inputValue(), text);
  await page.reload();
  await login();
  assert.equal(await field.inputValue(), text);
  await press("Review rule");
  await page.route(
    draft,
    (route) => route.fulfill({ status: 503, json: { detail: "Unavailable" } }),
    { times: 1 },
  );
  await press("Save draft");
  await dialog.getByRole("alert").waitFor();
  await press("Change the rule");
  assert.equal(await field.inputValue(), text);
  await press("Back");
  await press("Back");
  await press("It was not a decision yet");
  const request = page.waitForRequest(draft);
  await press("Save draft");
  const payload = (await request).postDataJSON();
  assert.equal(payload.steps.length, 1);
  assert.equal(payload.steps[0].pack, "pdlc");
  assert.equal(payload.steps[0].guidance, rule);
  await screen("Saved, not live yet", "6-saved");
  await dialog.getByText(/Approval is blocked/).waitFor();
  await press("View comparison options");
  await dialog.getByRole("region", { name: "Sandbox comparison" }).waitFor();
  assert.equal(
    await page.getByLabel(/Guidance for this step/).inputValue(),
    rule,
  );
  await press("Close");
  await button("Prompt library").click();
  await press("Yes");
  await dialog.getByText(/Built-in example 2/).waitFor();
  await press("Yes");
  await screen("Nothing to fix", "9-done");
  assert.deepEqual(posts, ["draft", "draft"]);
  await page.setViewportSize({ width: 390, height: 844 });
  await press("Look at another example");
  await press("No, fix it");
  await press("Something else");
  await page.keyboard.press("Tab");
  await page.keyboard.type(text);
  assert.equal(await field.inputValue(), text);
  await press("Review rule");
  await press("Save draft");
  await dialog.getByText("Saved, not live yet").waitFor();
  await press("Advanced");
  assert.equal(
    await page.getByLabel(/Guidance for this step/).inputValue(),
    rule + "\n" + text,
  );
  assert.deepEqual(posts, ["draft", "draft", "draft"]);
  console.log("Guided flow, recovery, isolation and draft save passed.");
}
(async () => {
  const b = await chromium.launch({ channel: "chrome" });
  try {
    await check(await b.newPage());
  } finally {
    await b.close();
  }
})();
