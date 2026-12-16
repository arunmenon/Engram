import {
  PromptComparison,
  type Comparison,
  type Dataset,
} from "./PromptComparison";
import { useEffect, useRef, useState } from "react";
import "./prompt-library.css";
import { TeachEngram, start, type Lesson } from "./TeachEngram";

type Step = "extraction" | "intent" | "hyde";
type Target = { pack: string; kind: "node" | "edge"; target: string };
type Term = Target & { term: string; description: string };
type Scope = { step: Step; pack: string | null };
type Guidance = Scope & {
  guidance: string | null;
  examples: string[];
  terminology: Term[];
};
type Library = {
  can_approve: boolean;
  contributors: string[];
  comparison_warning: string | null;
  approval: {
    approved_by: string;
    approved_at: string;
    handoff_digest: string;
  } | null;
  author: string | null;
  dataset: Dataset | null;
  comparison: Comparison | null;
  tenant: string;
  revision: number;
  base: string;
  steps: Guidance[];
  active_steps: Guidance[];
  model: string;
  manifest: string;
  candidate: string;
  active_version: string | null;
  stale: boolean;
  targets: Target[];
  scopes: (Scope & { enabled: boolean; nodes?: string[]; edges?: string[] })[];
  history: {
    revision: number;
    author: string;
    created: string;
    action: string;
    base: string;
  }[];
};
type Rendered = Scope & { baseline: string; candidate: string };
type Props = {
  tenants: string[];
  operator: string;
  request: (path: string, method?: string, body?: unknown) => Promise<any>;
};
const names = {
  extraction: "Extract facts",
  intent: "Understand a question",
  hyde: "Expand a search",
};
const help = {
  extraction:
    "Suggest entities and links from event text. Changing guidance may require replaying earlier events.",
  intent:
    "Classify a question before searching the graph. This step is shared across packs.",
  hyde: "Generate a possible passage to improve search. This shared step runs only when requested and enabled.",
};
const keyOf = (s: Scope) => s.step + "/" + (s.pack || "");
const targetId = (t: Target) => [t.pack, t.kind, t.target].join("/");
// Server JSON key order may differ from the editor's insertion order.
function stable(value: unknown) {
  return JSON.stringify(value, (_, item) =>
    item && typeof item === "object" && !Array.isArray(item)
      ? Object.fromEntries(
          Object.keys(item)
            .sort()
            .map((key) => [key, item[key]]),
        )
      : item,
  );
}
const equal = (a: unknown, b: unknown) => stable(a) === stable(b);

export function PromptLibrary({ tenants, operator, request }: Props) {
  const modal = useRef<HTMLDialogElement>(null);
  const [advanced, setAdvanced] = useState(false);
  const [open, setOpen] = useState(false);
  const [tenant, setTenant] = useState(tenants[0]);
  return (
    <>
      <button
        className="wb-secondary"
        onClick={() => {
          setAdvanced(false);
          setOpen(true);
          modal.current?.showModal();
        }}
      >
        Prompt library
      </button>
      <dialog
        className="prompt-library"
        aria-labelledby="prompt-title"
        ref={modal}
        onClose={() => setOpen(false)}
      >
        <header>
          <h2 id="prompt-title">
            {advanced ? "Prompt library" : "Teach Engram"}
          </h2>
          <button className="wb-text" onClick={() => setAdvanced(!advanced)}>
            {advanced ? "Teach Engram" : "Advanced"}
          </button>
          <button className="wb-text" onClick={() => modal.current?.close()}>
            {advanced ? "Close" : "Exit"}
          </button>
        </header>
        {open && (
          <Editor
            key={tenant}
            {...{
              tenant,
              tenants,
              setTenant,
              operator,
              request,
              advanced,
              setAdvanced,
            }}
          />
        )}
      </dialog>
    </>
  );
}

function Editor({
  advanced,
  setAdvanced,
  tenant,
  tenants,
  setTenant,
  operator,
  request,
}: Props & {
  advanced: boolean;
  setAdvanced: (value: boolean) => void;
  tenant: string;
  setTenant: (value: string) => void;
}) {
  const [lesson, setLesson] = useState<Lesson>(start);
  const [record, setRecord] = useState<Library>();
  const [steps, setSteps] = useState<Guidance[]>([]);
  const [selected, select] = useState(0);
  const [query, setQuery] = useState("What was approved?");
  const [text, setText] = useState(
    "The team approved the request after review.",
  );
  const [preview, setPreview] = useState<Rendered[]>();
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [conflict, setConflict] = useState(false);
  const [busy, setBusy] = useState(false);
  const selectedStep = useRef<HTMLButtonElement>(null);
  const approvalStatus = useRef<HTMLParagraphElement>(null);
  const feedback = useRef<HTMLDivElement>(null);
  const jumpToComparison = useRef(false);
  const reviewTarget = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (advanced && jumpToComparison.current) {
      jumpToComparison.current = false;
      reviewTarget.current?.focus();
      reviewTarget.current?.scrollIntoView({ block: "center" });
    }
  }, [advanced]);
  const comparison = useRef<HTMLElement>(null);
  useEffect(() => {
    if (busy) return;
    if (notice === "Approved" || notice.startsWith("Verified handoff"))
      approvalStatus.current?.focus();
    else if (preview) comparison.current?.focus();
    else if (error || notice.startsWith("Saved")) feedback.current?.focus();
    else if (notice.startsWith("Removed ")) selectedStep.current?.focus();
  }, [busy, preview, error, notice]);
  const url = "/prompts/" + encodeURIComponent(tenant);
  const storage =
    "engram-edit:" +
    encodeURIComponent(operator) +
    ":prompts:" +
    encodeURIComponent(tenant);
  useEffect(() => {
    let current = true;
    request(url)
      .then((data: Library) => {
        if (!current) return;
        setRecord(data);
        setSteps(data.steps);
        try {
          const local = JSON.parse(sessionStorage.getItem(storage) || "null");
          if (local) {
            // A guided correction is independent of the steps fetched when the tab opened.
            // Only recover actual Advanced edits over the latest saved draft.
            if (local.steps) {
              if (
                local.base !== data.base ||
                (local.revision !== data.revision &&
                  !equal(local.steps, data.steps))
              )
                setConflict(true);
              setSteps(local.steps);
            } else if (local.lesson && local.base !== data.base) {
              setConflict(true);
            }
            if (local.lesson) setLesson(local.lesson);
            setText(local.text);
            setQuery(local.query);
            setNotice("Recovered your unsaved input from this tab.");
          }
        } catch {
          setError(
            "Tab recovery is unavailable. Save your draft before closing.",
          );
        }
      })
      .catch((err) => {
        if (current) setError(err.message);
      });
    return () => {
      current = false;
    };
  }, [tenant]);
  const recoveringLesson =
    lesson.page !== "saved" &&
    !equal(lesson, start) &&
    (lesson.page !== "done" || !equal(lesson.rules, start.rules));
  const dirty = record && !equal(record.steps, steps);
  useEffect(() => {
    if (!record || conflict) return;
    try {
      if (
        recoveringLesson ||
        dirty ||
        query !== "What was approved?" ||
        text !== "The team approved the request after review."
      )
        sessionStorage.setItem(
          storage,
          JSON.stringify({
            base: record.base,
            revision: record.revision,
            steps: dirty ? steps : undefined,
            lesson: recoveringLesson ? lesson : undefined,
            query,
            text,
          }),
        );
      else sessionStorage.removeItem(storage);
    } catch {
      setError("Tab recovery is unavailable. Save your draft before closing.");
    }
  }, [steps, record, text, query, conflict, lesson]);
  const scope = record?.scopes[selected] ?? record?.scopes[0];
  const unavailable = steps.filter(
    (step) => !record?.scopes.some((s) => keyOf(s) === keyOf(step)),
  );
  const item = scope && steps.find((s) => keyOf(s) === keyOf(scope));
  const rendered = preview?.find((s) => scope && keyOf(s) === keyOf(scope));
  const targets =
    record?.targets.filter(
      (t) =>
        !scope?.pack ||
        (scope.pack === t.pack &&
          (t.kind === "node" ? scope.nodes : scope.edges)?.includes(t.target)),
    ) || [];
  const terms = item?.terminology || [];
  const examples = item?.examples || [];
  function invalidate() {
    setPreview(undefined);
    setNotice("");
    setError("");
  }
  function edit(patch: Partial<Guidance> | null) {
    if (!scope) return;
    const next = steps.filter((s) => keyOf(s) !== keyOf(scope));
    const changed = {
      step: scope.step,
      pack: scope.pack,
      guidance: null,
      examples: [],
      terminology: [],
      ...item,
      ...patch,
    };
    if (
      patch &&
      (changed.guidance ||
        changed.examples.length ||
        changed.terminology.length)
    )
      next.push(changed);
    invalidate();
    setSteps(next);
  }
  function term(index: number, patch: Partial<Term>) {
    edit({
      terminology: terms.map((t, i) => (i === index ? { ...t, ...patch } : t)),
    });
  }
  async function runComparison(refresh: boolean, reviewed?: string, calls = 0) {
    if (!record || !record.dataset || busy) return;
    invalidate();
    setBusy(true);
    try {
      const updated: Library = refresh
        ? await request(url)
        : await request(url + "/compare", "POST", {
            base: record.base,
            revision: record.revision,
            dataset: record.dataset.digest,
            backend: record.dataset.backend,
            openai_calls: calls,
            previous_run: record.comparison?.id,
            reviewed,
          });
      if (updated.revision !== record.revision || updated.base !== record.base)
        throw new Error(
          "The saved version changed. Reopen the library to review it.",
        );
      setRecord(updated);
    } finally {
      setBusy(false);
    }
  }
  async function review(download: boolean) {
    const run = record?.comparison;
    if (
      !record?.can_approve ||
      !run?.seal ||
      busy ||
      dirty ||
      conflict ||
      record.stale
    )
      return;
    invalidate();
    setBusy(true);
    try {
      const data = await request(
        url + (download ? "/handoff" : "/approve"),
        "POST",
        {
          base: record.base,
          revision: record.revision,
          run_id: run.id,
          seal: run.seal,
        },
      );
      if (!download) {
        await runComparison(true);
        setNotice("Approved");
        return;
      }
      const verification = await request(url + "/handoff/verify", "POST", data);
      if (
        verification?.valid !== true ||
        data.handoff_digest !== record.approval?.handoff_digest
      )
        throw new Error(
          "Verification failed. Reopen the library and review the comparison.",
        );
      const link = document.createElement("a");
      link.href = URL.createObjectURL(
        new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }),
      );
      link.download = "prompt-handoff-" + record.revision + ".json";
      link.click();
      setNotice("Verified handoff download requested.");
      setTimeout(() => URL.revokeObjectURL(link.href), 30000);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Review failed. Refresh before retrying.",
      );
    } finally {
      setBusy(false);
    }
  }
  async function perform(
    action: "preview" | "draft" | "restore",
    source?: number,
    guidedSteps?: Guidance[],
  ) {
    if (!record || busy || conflict) return;
    setNotice("");
    if (action !== "restore") {
      for (const draft of guidedSteps ?? steps) {
        const blank = draft.terminology.findIndex(
          (t) => !t.term.trim() || !t.description.trim(),
        );
        const example = draft.examples.findIndex((t) => !t.trim());
        if (blank !== -1 || example !== -1) {
          const index = record.scopes.findIndex(
            (s) => keyOf(s) === keyOf(draft),
          );
          if (index >= 0) select(index);
          setError(
            blank !== -1
              ? "Complete the name and description for term " +
                  (blank + 1) +
                  ", or remove it."
              : "Complete example " + (example + 1) + ", or remove it.",
          );
          return;
        }
      }
      if (action === "preview" && !query.trim()) {
        select(record.scopes.findIndex((s) => s.step === "intent"));
        setError("Enter a sample question to preview the retrieval prompts.");
        return;
      }
    }
    setBusy(true);
    invalidate();
    try {
      const body = {
        base: record.base,
        revision: record.revision,
        ...(action === "restore"
          ? { source }
          : { steps: guidedSteps ?? steps }),
        ...(action === "preview" ? { query, text } : {}),
      };
      const result = await request(url + "/" + action, "POST", body);
      if (action === "preview") {
        setPreview(result.prompts);
        setNotice("Preview ready. No model was called.");
      } else {
        setRecord(result);
        setSteps(result.steps);
        if (guidedSteps) setLesson({ ...start, page: "saved" });
        else if (lesson.page === "saved") setLesson(start);
        setNotice(
          "Saved draft " +
            result.revision +
            ". The configured prompts are unchanged.",
        );
      }
    } catch (err) {
      setError((err as Error).message + " Your edits are still here.");
    } finally {
      setBusy(false);
    }
  }
  const target = record?.scopes.find(
    (s) =>
      s.step === "extraction" &&
      s.enabled &&
      s.pack === "pdlc" &&
      s.nodes?.includes("Decision"),
  );
  const prior = steps.find((s) => target && keyOf(s) === keyOf(target));
  function saveRule(value: string) {
    if (!target || dirty || record?.stale || unavailable.length) return;
    const previous = prior?.guidance ?? "";
    if (previous.split("\n").includes(value)) {
      setError(
        "This rule is already in your instructions. Review it in Advanced.",
      );
      return;
    }
    const next: Guidance = {
      step: target.step,
      pack: target.pack,
      examples: [],
      terminology: [],
      ...prior,
      guidance: previous ? previous + "\n" + value : value,
    };
    perform("draft", undefined, [...steps.filter((s) => s !== prior), next]);
  }
  if (!advanced)
    return (
      <>
        <div className="teach-tenant">
          <label>
            Tenant{" "}
            <select
              disabled={busy}
              value={tenant}
              onChange={(e) => setTenant(e.target.value)}
            >
              {tenants.map((t) => (
                <option key={t}>{t}</option>
              ))}
            </select>
          </label>
          {target && <span>PDLC · Decisions</span>}
          {notice.startsWith("Recovered") && (
            <span role="status">{notice}</span>
          )}
        </div>
        {!record ? (
          <p className="teach-info" role="status">
            {error || "Loading examples…"}
          </p>
        ) : !target ? (
          <p className="teach-info">
            This tenant does not use the decision example. Open Advanced to
            review its instructions.
          </p>
        ) : conflict || record.stale || unavailable.length || dirty ? (
          <p className="teach-info" role="alert">
            Review the existing changes in Advanced before adding a rule. Your
            work is still here.
          </p>
        ) : (
          <TeachEngram
            lesson={lesson}
            setLesson={(next) => {
              invalidate();
              setLesson(next);
            }}
            existing={prior?.guidance ?? ""}
            busy={busy}
            error={error}
            save={saveRule}
            warning={record.comparison_warning}
            openTest={
              record.dataset
                ? () => {
                    jumpToComparison.current = true;
                    setAdvanced(true);
                  }
                : undefined
            }
          />
        )}
      </>
    );
  return (
    <div className="pl-body">
      <div className="pl-line">
        <label>
          Tenant
          <select
            disabled={busy}
            value={tenant}
            onChange={(e) => setTenant(e.target.value)}
          >
            {tenants.map((t) => (
              <option key={t}>{t}</option>
            ))}
          </select>
        </label>
        {record && (
          <p>
            {record.model} · {record.active_version || "Engine defaults"} ·{" "}
            {record.revision ? "Draft " + record.revision : "No saved draft"}
          </p>
        )}
      </div>
      {!record && error && <p role="alert">{error}</p>}
      {notice.startsWith("Recovered") && <p role="status">{notice}</p>}
      {!record && !error && <p role="status">Loading prompts…</p>}
      {record && scope && (
        <>
          {conflict && (
            <section>
              <p role="alert">
                The tenant configuration or saved draft changed. Your tab still
                has your earlier edits. Choose which version to keep editing.
              </p>
              <div className="pl-line">
                <button onClick={() => setConflict(false)}>
                  Keep my edits
                </button>
                <button
                  className="wb-secondary"
                  onClick={() => {
                    setSteps(record.steps);
                    setConflict(false);
                    invalidate();
                  }}
                >
                  Load saved draft
                </button>
              </div>
            </section>
          )}
          {record.stale && (
            <p role="alert">
              The configuration changed. Review these edits against the new
              baseline before saving again.
            </p>
          )}
          {notice.startsWith("Removed ") && <div role="status">{notice}</div>}
          {unavailable.length > 0 && (
            <section aria-label="Unavailable prompt steps">
              <p role="alert">
                These steps are no longer available. Remove them from this draft
                before previewing or saving. Saved history stays intact.
              </p>
              {unavailable.map((step) => (
                <details key={keyOf(step)} open>
                  <summary>
                    {names[step.step]} · {step.pack}
                  </summary>
                  <pre>{JSON.stringify(step, null, 2)}</pre>
                  <button
                    disabled={busy || conflict}
                    onClick={() => {
                      invalidate();
                      setSteps(steps.filter((s) => keyOf(s) !== keyOf(step)));
                      setNotice(
                        `Removed ${names[step.step]} · ${step.pack} from this draft. Save to keep this change.`,
                      );
                    }}
                  >
                    Remove {names[step.step]} · {step.pack}
                  </button>
                </details>
              ))}
            </section>
          )}
          <fieldset disabled={busy || conflict} className="pl-grid">
            <nav aria-label="Prompt steps">
              {record.scopes.map((s, i) => (
                <button
                  key={keyOf(s)}
                  ref={selected === i ? selectedStep : undefined}
                  aria-pressed={selected === i}
                  onClick={() => select(i)}
                >
                  {names[s.step]}
                  <small>
                    {s.pack || "Sandbox only"} ·{" "}
                    {s.enabled ? "Enabled" : "Disabled"}
                  </small>
                  <small>
                    {steps.some((x) => keyOf(x) === keyOf(s))
                      ? "Custom guidance"
                      : "Inherited"}
                  </small>
                </button>
              ))}
              {!record.scopes.some((s) => s.step === "extraction") && (
                <p>No extraction profile is configured for this tenant.</p>
              )}
            </nav>
            <section>
              <h3>{names[scope.step]}</h3>
              <p>{help[scope.step]}</p>
              {scope.step !== "extraction" && (
                <p>
                  Search questions stay inside Engram. These settings apply only
                  to synthetic sandbox comparisons. They cannot enable external
                  calls for API searches.
                </p>
              )}
              {scope.step === "hyde" && (
                <p>
                  This sandbox has no embedding service. You can inspect the
                  request, but a changed expansion prompt cannot qualify for
                  approval.
                </p>
              )}
              {!scope.enabled && (
                <p>
                  Disabled in the configuration. Editing a prompt cannot enable
                  it.
                </p>
              )}
              <label>
                Guidance for this step
                {scope.step === "extraction" && (
                  <small>
                    Tell Engram which facts to include or skip. This adds to the
                    pack’s rules and cannot replace them. Leave blank to use the
                    default instructions.
                  </small>
                )}
                <textarea
                  rows={4}
                  maxLength={8192}
                  value={item?.guidance || ""}
                  onChange={(e) => edit({ guidance: e.target.value || null })}
                />
                <small>
                  Up to 8 KiB per step, including terminology, examples and
                  formatting.
                </small>
              </label>
              {terms.map((t, i) => (
                <div className="pl-term" key={i}>
                  <label>
                    Term {i + 1}
                    <input
                      value={t.term}
                      onChange={(e) => term(i, { term: e.target.value })}
                    />
                  </label>
                  <label>
                    Meaning in this pack
                    <select
                      value={targetId(t)}
                      onChange={(e) =>
                        term(
                          i,
                          targets.find((x) => targetId(x) === e.target.value)!,
                        )
                      }
                    >
                      {targets.map((target) => (
                        <option key={targetId(target)} value={targetId(target)}>
                          {target.target} · {target.pack} ·{" "}
                          {target.kind === "node" ? "Entity" : "Link"}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label>
                    Description
                    <input
                      value={t.description}
                      onChange={(e) => term(i, { description: e.target.value })}
                    />
                  </label>
                  <button
                    className="wb-text"
                    onClick={() =>
                      edit({ terminology: terms.filter((_, j) => j !== i) })
                    }
                  >
                    Remove term {i + 1}
                  </button>
                </div>
              ))}
              {examples.map((example, i) => (
                <div key={i}>
                  <label>
                    Example {i + 1}
                    <textarea
                      rows={2}
                      value={example}
                      onChange={(e) =>
                        edit({
                          examples: examples.map((x, j) =>
                            j === i ? e.target.value : x,
                          ),
                        })
                      }
                    />
                  </label>
                  <button
                    className="wb-text"
                    onClick={() =>
                      edit({ examples: examples.filter((_, j) => j !== i) })
                    }
                  >
                    Remove example {i + 1}
                  </button>
                </div>
              ))}
              <div className="pl-line">
                {!!targets.length && terms.length < 64 && (
                  <button
                    className="wb-secondary"
                    onClick={() =>
                      edit({
                        terminology: [
                          ...terms,
                          { ...targets[0], term: "", description: "" },
                        ],
                      })
                    }
                  >
                    Add term
                  </button>
                )}
                {examples.length < 10 && (
                  <button
                    className="wb-secondary"
                    onClick={() => edit({ examples: [...examples, ""] })}
                  >
                    Add example
                  </button>
                )}
                {item && (
                  <button className="wb-text" onClick={() => edit(null)}>
                    Use default for this step
                  </button>
                )}
              </div>
              {scope.pack ? (
                <label>
                  Sample event text
                  <textarea
                    rows={2}
                    value={text}
                    maxLength={20000}
                    onChange={(e) => {
                      invalidate();
                      setText(e.target.value);
                    }}
                  />
                  <small>
                    Preview uses this text with no existing graph items.
                  </small>
                </label>
              ) : (
                <label>
                  Sample question
                  <input
                    value={query}
                    maxLength={4096}
                    onChange={(e) => {
                      invalidate();
                      setQuery(e.target.value);
                    }}
                  />
                  <small>
                    Applies to graph search. Artifact lookup bypasses these
                    steps.
                  </small>
                </label>
              )}
              <div className="pl-line">
                <button
                  className="wb-secondary"
                  disabled={!!unavailable.length}
                  onClick={() => perform("preview")}
                >
                  Preview prompts
                </button>
                <button
                  disabled={!!unavailable.length || (!dirty && !record.stale)}
                  onClick={() => perform("draft")}
                >
                  {busy ? "Working…" : "Save draft"}
                </button>
                <span>{dirty ? "Unsaved edits" : "No unsaved edits"}</span>
              </div>
              <div ref={feedback} tabIndex={-1}>
                {error && <p role="alert">{error}</p>}
                {notice.startsWith("Saved") && <p role="status">{notice}</p>}
              </div>
              <p>
                Saving changes only the draft. Activation happens separately.
              </p>
            </section>
          </fieldset>
          {rendered && (
            <section
              ref={comparison}
              className="pl-result"
              tabIndex={-1}
              aria-label="Preview results"
            >
              <p role="status">{notice}</p>
              <h3>
                {equal(rendered.baseline, rendered.candidate)
                  ? "No change to this prompt"
                  : "Compare rendered prompts"}
              </h3>
              <div>
                {(["Configured", "Draft"] as const).map((title) => {
                  const value =
                    title === "Configured"
                      ? record.active_steps.find(
                          (s) => keyOf(s) === keyOf(scope),
                        )
                      : item;
                  return (
                    <article key={title}>
                      <strong>{title}</strong>
                      {!value && <p>Engine defaults</p>}
                      {value?.guidance && <p>{value.guidance}</p>}
                      {value?.terminology.map((t, i) => (
                        <p key={i}>
                          <strong>{t.term}</strong> → {t.pack} · {t.target}
                          <br />
                          {t.description}
                        </p>
                      ))}
                      {value?.examples.map((example, i) => (
                        <p key={i}>
                          Example {i + 1} · {example}
                        </p>
                      ))}
                    </article>
                  );
                })}
              </div>
              <details>
                <summary>Full rendered prompts</summary>
                <div className="pl-code">
                  {[
                    ["Configured", rendered.baseline],
                    ["Draft", rendered.candidate],
                  ].map(([title, body]) => (
                    <article key={title}>
                      <strong>{title}</strong>
                      <pre tabIndex={0} aria-label={title + " rendered prompt"}>
                        {body}
                      </pre>
                    </article>
                  ))}
                </div>
              </details>
            </section>
          )}
          {record.dataset && (
            <div ref={reviewTarget} tabIndex={-1}>
              {record.comparison_warning && (
                <p role="alert">{record.comparison_warning}</p>
              )}
              <PromptComparison
                key={record.revision}
                dataset={record.dataset}
                model={record.model}
                comparison={record.comparison}
                revision={record.revision}
                unavailable={
                  !!dirty || conflict || record.stale || !record.revision
                }
                busy={busy}
                run={(reviewed, calls) => runComparison(false, reviewed, calls)}
                refresh={() => runComparison(true)}
              />
            </div>
          )}
          {record.comparison?.seal && (
            <section aria-label="Prompt approval">
              <h3>
                Review saved draft {record.revision} by {record.author}
              </h3>
              <p>
                Contributors excluded from approval:{" "}
                {record.contributors.join(", ")}
              </p>
              <p>
                Intent and search expansion are sandbox-only. Custom extraction
                guidance makes the event write atomic. If a proposal fails
                validation, the worker writes none of that event’s extracted
                facts. Failed events are retried and repeated failures go to the
                dead-letter queue.
              </p>
              {record.approval ? (
                <p role="status" tabIndex={-1} ref={approvalStatus}>
                  Approved by {record.approval.approved_by} at{" "}
                  {record.approval.approved_at}. No activation requested.{" "}
                  {notice.startsWith("Verified handoff") && notice}
                </p>
              ) : (
                <p>
                  Approval requires a separate tenant administrator and a
                  passing OpenAI comparison on Spanner. Passing these examples
                  does not guarantee improvement on other inputs.
                </p>
              )}
              {record.can_approve && (
                <fieldset
                  key={record.comparison.seal}
                  disabled={busy || !!dirty || conflict || record.stale}
                >
                  <legend>Handoff for {record.tenant}</legend>
                  {record.approval ? (
                    <>
                      <p>
                        This file contains tenant prompt content. Keep it within
                        the authorized review process.
                      </p>
                      <button type="button" onClick={() => review(true)}>
                        Verify and download handoff
                      </button>
                    </>
                  ) : (
                    <form
                      onSubmit={(event) => {
                        event.preventDefault();
                        void review(false);
                      }}
                    >
                      <label>
                        <input type="checkbox" required /> I reviewed this
                        draft, baseline variation and whether earlier events
                        need replay.
                      </label>
                      <button type="submit">
                        Approve draft {record.revision} for handoff
                      </button>
                    </form>
                  )}
                </fieldset>
              )}
            </section>
          )}
          <details>
            <summary>Version history and fingerprints</summary>
            <p>Configured · {record.manifest}</p>
            <p>Last saved · {record.candidate}</p>
            {dirty && <p>Save your edits before restoring a previous draft.</p>}
            {[...record.history].reverse().map((r) => (
              <div key={r.revision} className="pl-line">
                <span>
                  Draft {r.revision} · {r.action} by {r.author} ·{" "}
                  {new Date(r.created).toLocaleString()}
                </span>
                {r.revision !== record.revision &&
                  (r.base === record.base ? (
                    <button
                      className="wb-secondary"
                      disabled={busy || !!dirty || conflict}
                      onClick={() => perform("restore", r.revision)}
                    >
                      Restore draft {r.revision}
                    </button>
                  ) : (
                    <span>Configuration changed</span>
                  ))}
              </div>
            ))}
            <p>Restoring creates a draft. It cannot reverse graph writes.</p>
          </details>
        </>
      )}
    </div>
  );
}
