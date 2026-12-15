const { chromium } = require("playwright");
const assert = require("node:assert/strict");
(async () => {
  const browser = await chromium.launch();
  try {
    const story = await browser.newPage();
    story.setDefaultTimeout(5000);
    story.on("pageerror", (e) => console.error(e.message));
    let sends = 0;
    story.on("request", (r) => {
      if (r.url().endsWith("/explain")) sends++;
    });
    const origin = "http://127.0.0.1:18303";
    await story.goto(origin + "/workbench.html");
    await story.getByLabel("Operator access token").fill("fixture");
    await story.getByRole("button", { name: "Open workspace" }).click();
    await story.getByRole("button", { name: /Local story/ }).click();
    assert.equal(
      await story.getByRole("button", { name: "Build the pack" }).count(),
      0,
    );
    await story
      .locator("summary")
      .filter({ hasText: /FAILED/ })
      .first()
      .click();
    const explain = story
      .getByRole("button", { name: "Explain this check" })
      .first();
    const prompts = [];
    for (const accepted of [false, true, false]) {
      story.once("dialog", (d) => {
        prompts.push(d.message());
        return accepted ? d.accept() : d.dismiss();
      });
      await explain.click();
      if (accepted)
        await story
          .getByText("Inspect the input before deciding.", { exact: true })
          .first()
          .waitFor();
    }
    assert.equal(sends, 1);
    assert.equal(prompts.length, 3);
    assert(
      prompts.every(
        (p) => p.includes("local only") && p.includes("local-scripted"),
      ),
    );
    const drafts = await story.request.get(origin + "/admin/tenants", {
      headers: { authorization: "Bearer fixture" },
    });
    const [saved] = (await drafts.json()).filter(
      (d) => d.content.name === "Local story",
    );
    assert.equal(saved.content.data_policy, "local_only");
    assert(!saved.content.redaction_confirmed);
    console.log(
      "Incident story",
      saved.revision,
      prompts.length,
      sends,
      saved.content.data_policy,
    );
    await story.close();
    if (process.argv.includes("--story-only")) return;
    const combined = process.argv.includes("--combined");
    for (const mode of [
      "Recover",
      "Plain",
      "Direct",
      "Trust",
      ...(combined ? ["Groups", "Repeat"] : []),
    ]) {
      for (const [width, entity, target] of [
        [1350, "Payment", "Customer"],
        [430, "Deal", "Account"],
      ]) {
        if (mode === "Trust" && entity !== "Payment") continue;
        const page = await browser.newPage({
          viewport: { width, height: 900 },
        });
        page.setDefaultTimeout(12000);
        const url = "http://127.0.0.1:18303";
        let sent = 0;
        page.on("request", (r) => {
          if (r.url().endsWith("/author")) sent++;
        });
        page.on("pageerror", (e) => console.log(e.message));
        const api = async (path, data) => {
          const r = await page.request.fetch(url + "/admin/tenants" + path, {
            headers: { authorization: "Bearer fixture" },
            method: data ? "POST" : "GET",
            data,
          });
          if (!r.ok()) throw Error(await r.text());
          return r.json();
        };
        const draft = await api("", {
          name: mode + entity + Date.now(),
          environment: "demo",
          data_policy: entity === "Payment" ? "undecided" : "local_only",
        });
        await page.goto(url + "/workbench.html");
        const click = (name) =>
          page.getByRole("button", { name }).first().click();
        await page.getByLabel("Operator access token").fill("fixture");
        await click("Open workspace");
        if (mode === "Recover") {
          // Simulate unsaved input restored beside a previously checked policy.
          await page.evaluate((d) => {
            const content = {
              ...d.content,
              scope: "Recovered scope",
              data_policy: "provider_allowed",
              redaction_confirmed: true,
              sources: [
                {
                  id: "restored",
                  name: "Notes",
                  kind: "specification",
                  text: "Recovered source describing the customer relationship.",
                },
              ],
            };
            sessionStorage.setItem(
              "engram-edit:qa:" + d.id,
              JSON.stringify({
                revision: d.revision,
                savedAt: Date.now(),
                step: 2,
                content,
                sourceName: "",
                sourceText: "",
                sourceKind: "specification",
                authorPrompt: "",
              }),
            );
          }, draft);
          await click(new RegExp(draft.content.name));
          await click("Restore my input");
          page.once("dialog", (d) => d.dismiss());
          await click("Build the pack");
          assert.equal(sent, 0);
          page.once("dialog", (d) => d.accept());
          await click("Build the pack");
          await page
            .getByText("Conceptual draft", { exact: true })
            .first()
            .waitFor();
          assert.equal(sent, 1);
          const saved = await api("/" + draft.id);
          assert(saved.content.redaction_confirmed);
          assert.equal(
            saved.content.sources[0].text,
            "Recovered source describing the customer relationship.",
          );
          console.log(mode, entity, saved.revision, sent);
          await page.close();
          continue;
        }
        await click(new RegExp(draft.content.name));
        const began = Date.now();
        let left = entity.toLowerCase() + "_id",
          right = target.toLowerCase() + "_id";
        let statement =
          "Each " +
          entity +
          " links to the " +
          target +
          " referenced by " +
          right +
          ".";
        await page.getByLabel("Domain scope").fill(statement);
        assert.equal(
          await page.getByText("Data handling comes first").count(),
          0,
        );
        if (mode === "Plain") {
          await click("Start from this description");
          page.once("dialog", (d) => d.accept());
          await click("Build the pack");
          await page
            .getByText("Conceptual draft", { exact: true })
            .first()
            .waitFor();
          const result = await api("/" + draft.id);
          assert(!result.readiness.run.ready);
          assert(!result.readiness.approve.ready);
          console.log(mode, entity, result.revision);
          await page.close();
          continue;
        }
        await click("Add documents or examples");
        const submit = async (name, text) => {
          await page.getByPlaceholder(/Process guide/).fill(name);
          await page.getByLabel("Contents", { exact: true }).first().fill(text);
          const got = page.waitForResponse(
            (r) => r.request().method() === "PUT",
          );
          await click("Add and save source");
          assert.equal((await got).status(), 200);
        };
        if (mode === "Groups")
          await page.getByLabel("Ontology hint (optional)").fill(entity);
        await submit("Guide", statement);
        let schema = {
          type: "object",
          properties: {
            [left]: { type: "string" },
            [right]: { type: "string" },
            other_id: { type: "string" },
          },
        };
        await submit("Schema", JSON.stringify(schema));
        await page.getByText("Illustrative example from the schema").waitFor();
        await submit(
          "Events",
          JSON.stringify({
            producer_id: mode === "Trust" ? "billing" : "routine-feed",
            event_type: entity.toLowerCase() + ".created",
            payload: { [left]: "P17", [right]: "C42", other_id: "C99" },
          }),
        );
        await page
          .getByText(/How Engram understands/)
          .first()
          .click();
        page.once("dialog", (d) => d.dismiss());
        await click("Build the pack");
        assert.equal(sent, 0);
        page.once("dialog", (d) => d.accept());
        await click("Build the pack");
        if (mode === "Repeat") {
          await click("Use this answer");
          await click("Apply answers with the agent");
        }
        await page.getByLabel(/I checked the fields/).waitFor();
        assert.equal(sent, mode === "Repeat" ? 2 : 1);

        if (mode === "Groups") {
          await page.getByRole("heading", { name: target }).first().waitFor();
          await click("Edit assignments");
          await page.getByLabel("Ontology name").first().fill("Billing");
          await click("Save assignments");
          await page.getByRole("heading", { name: "Billing" }).waitFor();
          const stored = await api("/" + draft.id);
          assert.equal(stored.content.sources[0].ontology_hint, entity);
          assert.equal(stored.proposal.groups[0].name, "Billing");
          assert.equal(stored.group_review.links[0].end, target);
          assert(
            await page.evaluate(
              () => document.documentElement.scrollWidth <= window.innerWidth,
            ),
          );
          console.log(mode, draft.id, draft.revision, stored.revision, width);
          await click("Edit assignments");
          await page
            .getByLabel("Merge into")
            .last()
            .selectOption({ label: "Billing" });
          await click("Save assignments");
          await page.getByRole("heading", { name: "Billing" }).waitFor();
          await page.reload();
          await page.getByLabel("Operator access token").fill("fixture");
          await click("Open workspace");
          await click(new RegExp(draft.content.name));
          await page
            .getByText(/How Engram understands/)
            .first()
            .click();
          await page.getByRole("heading", { name: "Billing" }).waitFor();
          const merged = await api("/" + draft.id);
          assert.equal(merged.group_review.groups.length, 1);
          assert.deepEqual(merged.group_review.links, []);
          await click("Edit assignments");
          await click("Add or split ontology");
          const editor = page.getByRole("region", {
            name: "Ontology assignments",
          });
          await editor.getByLabel("Ontology name").last().fill(target);
          await editor.getByLabel(target, { exact: true }).first().uncheck();
          await editor.getByLabel(target, { exact: true }).last().check();
          await editor.getByLabel("Guide", { exact: true }).last().check();
          await click("Save assignments");
          await page.getByLabel(/I confirmed these assignments/).check();
        }
        await page.getByLabel(/I checked the fields/).check();
        await click(/accept for testing/);
        await page
          .getByText(/Questions to answer/)
          .first()
          .click();
        await page
          .getByText("Check these answers against your examples")
          .waitFor();
        await page
          .getByText("Check these answers against your examples")
          .evaluate((e) => e.scrollIntoView({ block: "start" }));
        assert(
          (await page.locator("body").evaluate((e) => e.scrollWidth)) <= width,
        );
        await page.getByText("View Events, example 1").click();
        await page
          .locator("details[open] pre")
          .filter({ hasText: "C42" })
          .first()
          .waitFor();
        await click("Confirm and run selected tests");
        await page.getByText(/Average answer score/).waitFor();
        let result = await api("/" + draft.id);
        if (mode === "Repeat") {
          assert.equal(result.clarifications.repeats, 1);
          assert.equal(result.proposal.decisions.length, 0);
        }
        if (mode === "Trust") {
          assert(!result.sandbox.passed);
          assert.deepEqual(result.sandbox.authority_checks, {
            billing: ["Customer:C42"],
          });
          await page.getByLabel(/Treat reports from billing/).check();
          await click("Confirm these choices for testing");
          await page
            .getByText("Sandbox source choices", { exact: true })
            .waitFor();
          await click("Run the examples");
          await page.getByText(/Average answer score/).waitFor();
          result = await api("/" + draft.id);
          assert.deepEqual(result.content.trusted_ids, ["billing"]);
          assert(result.content.trust_reviewed);
        }
        if (mode !== "Trust") {
          assert.deepEqual(result.sandbox.authority_checks, {});
          assert.equal(
            await page.getByText(/Which reports should count/).count(),
            0,
          );
        }
        const [q] = result.sandbox.evaluation.questions;
        assert.deepEqual(q.expected, [target + ":C42"]);
        assert.deepEqual(q.found, [
          target + (entity === "Payment" ? ":C42" : ":C99"),
        ]);
        assert.equal(result.sandbox.passed, entity === "Payment");
        if (entity === "Deal") assert(!result.readiness.approve.ready);
        console.log(
          mode,
          entity,
          result.revision,
          sent,
          q.f1,
          Date.now() - began,
        );
        await page.close();
      }
    }
  } finally {
    await browser.close();
  }
})();
