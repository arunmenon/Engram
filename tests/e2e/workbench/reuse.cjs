const { chromium } = require("playwright");
const assert = require("node:assert/strict");
(async () => {
  const browser = await chromium.launch();
  try {
    for (const width of [1350, 430]) {
      const page = await browser.newPage({ viewport: { width, height: 900 } });
      const base = "http://127.0.0.1:18303";
      const headers = { authorization: "Bearer fixture" };
      const draft = await (
        await page.request.post(base + "/admin/tenants", {
          headers,
          data: { name: "Reuse " + width, environment: "test" },
        })
      ).json();
      page.setDefaultTimeout(5000);
      await page.goto(base + "/workbench.html");
      const click = async (name) =>
        page.getByRole("button", { name, exact: true }).click();
      await page.getByLabel("Operator access token").fill("fixture");
      await click("Open workspace");
      await page
        .getByRole("button", { name: new RegExp("Reuse " + width) })
        .click();
      await page.getByLabel("Reuse crm 1.0.0").check();
      await click("Customize crm");
      await page
        .getByLabel("Find fields to require in crm")
        .fill("Require industry");
      await click("Review suggestions");
      await click("Require industry on crm.account.created");
      assert(
        await page.evaluate(
          () => document.documentElement.scrollWidth <= window.innerWidth,
        ),
      );
      const save = async () => {
        const wait = page.waitForResponse(
          (r) => r.request().method() === "PUT",
        );
        await click("Save changes");
        const record = await (await wait).json();
        return record;
      };
      const updated = await save();
      assert.deepEqual(updated.content.pack_pins.crm.required_fields, [
        { event: "crm.account.created", field: "industry" },
      ]);
      await page.reload();
      await page.getByLabel("Operator access token").fill("fixture");
      await click("Open workspace");
      await page
        .getByRole("button", { name: new RegExp("Reuse " + width) })
        .click();
      await click("Undo industry");
      await page
        .getByLabel("Find fields to require in crm")
        .fill("Make industry optional");
      await click("Review suggestions");
      assert.equal(
        await page
          .getByRole("button", {
            name: "Require industry on crm.account.created",
          })
          .count(),
        0,
      );
      await click("Dismiss suggestions");
      await click("Require industry on crm.account.created");
      await click("Reset crm");
      const restored = await save();
      assert.deepEqual(restored.content.pack_pins.crm.required_fields, []);
      console.log(
        browser.version(),
        draft.id,
        width,
        draft.revision,
        updated.revision,
        restored.revision,
      );
      await page.close();
    }
  } finally {
    await browser.close();
  }
})();
