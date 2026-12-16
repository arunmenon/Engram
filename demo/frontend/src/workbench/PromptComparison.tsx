import { useRef, useState } from "react";

type Check = { missing: string[]; unexpected: string[] };
type Arm = Check & {
  name: string;
  checks_passed: boolean;
  attempted?: number;
  verified?: number;
  run_id: string;
  sandbox?: {
    slot_manifest?: string;
    slot_bundle?: string;
    epoch?: number;
    cleanup?: string;
  };
  manifest: string;
  backend: string;
  entities: string[];
  links: string[];
  questions: (Check & { text: string; ranked: string[]; truncated: boolean })[];
  dispatches: {
    step: string;
    pack: string | null;
    request_digest: string;
    transport: string;
  }[];
  receipts?: {
    model: string;
    completion_digest: string;
    prompt_tokens: number;
    completion_tokens: number;
  }[];
  issues?: { code: string; step: string; pack: string | null }[];
  outcomes: {
    dispatched?: boolean;
    step: string;
    pack: string | null;
    outcome: string;
    reason: string;
  }[];
};
export type Dataset = {
  backend: string;
  openai_calls: number;
  version: string;
  digest: string;
  examples: number;
  questions: string[];
};
export type Comparison = {
  id: string;
  status: string;
  author: string;
  revision: number;
  attempts?: number;
  seal?: string;
  progress: Record<string, { event: number; phase: string }>;
  report?: {
    arms: Arm[];
    baseline_variance: boolean | null;
    baseline_comparable?: boolean;
    graph_changes?: boolean;
    output_changes?: string[];
    mode: string;
  };
};

const armName: Record<string, string> = {
  baseline: "Configured",
  repeat: "Repeat control",
  candidate: "Draft",
};
function Differences({ value }: { value: Check }) {
  return (
    <>
      {value.missing.map((id) => (
        <p className="pc-issue" key={id}>
          Missing · {id}
        </p>
      ))}
      {value.unexpected.map((id) => (
        <p className="pc-issue" key={id}>
          Unexpected · {id}
        </p>
      ))}
    </>
  );
}
function requestChanges(configured: Arm, draft: Arm) {
  const steps = new Set(
    [...configured.dispatches, ...draft.dispatches].map((d) => d.step),
  );
  const requests = (arm: Arm, step: string) =>
    JSON.stringify(
      arm.dispatches
        .filter((d) => d.step === step)
        .map((d) => [d.pack, d.request_digest]),
    );
  const changed = [...steps].filter(
    (step) => requests(configured, step) !== requests(draft, step),
  );
  return changed.length
    ? "Changed requests · " + changed.join(", ")
    : "No changes to the requests sent in this sample.";
}

function Results({ arm, mode }: { arm: Arm; mode: string }) {
  const delivery = arm.dispatches.some(
    (d) => d.step === "extraction" && d.pack === "pdlc",
  );
  const decision = /^Decision:[a-f0-9]{64}$/;
  const identityMismatch =
    delivery &&
    arm.missing.some((id) => decision.test(id)) &&
    arm.unexpected.some((id) => decision.test(id));
  const scopeTarget = (id: string) =>
    /^Decision:[a-f0-9]{64} APPLIES_TO (DesignElement:.+)$/.exec(id)?.[1];
  const missingTargets = new Set(arm.missing.map(scopeTarget));
  const extraScope =
    delivery &&
    arm.unexpected.some((id) => {
      const target = scopeTarget(id);
      return target !== undefined && !missingTargets.has(target);
    });
  const retrievalMatched =
    arm.questions.length > 0 &&
    arm.questions.every(
      (q) => !q.truncated && !q.missing.length && !q.unexpected.length,
    );
  const label =
    mode === "openai"
      ? "OpenAI"
      : mode === "scripted"
        ? "scripted"
        : "simulated";
  return (
    <article>
      <h4>{armName[arm.name]}</h4>
      <p className={arm.checks_passed ? "" : "pc-issue"}>
        {!arm.checks_passed
          ? "Review differences"
          : mode === "scripted"
            ? "This test cannot show the effect of your instruction"
            : "Sample checks passed"}
      </p>
      {arm.issues?.map((issue, i) => (
        <p className="pc-issue" key={i}>
          {issue.step}
          {issue.pack && " · " + issue.pack} · {issue.code.replace(/_/g, " ")}
        </p>
      ))}
      <strong>Graph records</strong>
      <p>
        {arm.entities.length}{" "}
        {arm.entities.length === 1 ? "entity" : "entities"} · {arm.links.length}{" "}
        {arm.links.length === 1 ? "link" : "links"}
      </p>
      {identityMismatch && (
        <p>
          Decision IDs depend on the exact statement. Check wording and
          punctuation against the source. A different ID also changes the links
          that refer to it.
        </p>
      )}
      {extraScope && (
        <p>
          The sample did not expect this APPLIES_TO link. Check whether the
          source supports the proposed design scope.
        </p>
      )}
      {(identityMismatch || extraScope) && retrievalMatched && (
        <p>Retrieval matched the expected events. The graph still differs.</p>
      )}
      <Differences value={arm} />
      {!arm.questions.length && (
        <p role="status">
          Retrieval did not run. Review extraction errors before comparing
          ranked results.
        </p>
      )}
      {arm.questions.map((q, i) => (
        <div key={i}>
          <strong>{q.text}</strong>
          <p>
            {q.ranked.length} ranked{" "}
            {q.ranked.length === 1 ? "result" : "results"}
            {q.truncated ? " · truncated" : ""}
          </p>
          <Differences value={q} />
          <details>
            <summary>Ranked evidence</summary>
            <ol>
              {q.ranked.map((id) => (
                <li key={id}>{id}</li>
              ))}
            </ol>
          </details>
        </div>
      ))}
      <details>
        <summary>Entities and links</summary>
        {[...arm.entities, ...arm.links].map((id, i) => (
          <p key={i}>{id}</p>
        ))}
      </details>
      <strong>Prompt activity</strong>
      <p>
        {mode === "scripted"
          ? arm.dispatches.length +
            " scripted " +
            (arm.dispatches.length === 1 ? "call" : "calls")
          : arm.attempted === undefined || arm.verified === undefined
            ? "Verified call counts unavailable"
            : label +
              " · " +
              arm.attempted +
              " attempted · " +
              arm.verified +
              " verified"}
      </p>
      {arm.outcomes.map((row, i) => (
        <p key={i}>
          {row.step}
          {row.pack && " · " + row.pack} ·{" "}
          {row.reason === "not_applied_no_embedding"
            ? "Passage generated but not used for retrieval. No embedding was available."
            : row.outcome === "generated"
              ? row.dispatched
                ? label + " response"
                : "call unverified"
              : row.outcome + " · " + row.reason.replace(/_/g, " ")}
          {row.step === "extraction" &&
            row.outcome === "generated" &&
            row.reason === "no_proposals" &&
            " · Extraction returned no proposals. Check whether the source states the expected facts."}
        </p>
      ))}
      <details>
        <summary>Run evidence</summary>
        <p>
          {arm.backend} · {arm.run_id}
        </p>
        <p>Tenant manifest · {arm.manifest}</p>
        {arm.backend === "spanner" && (
          <>
            <p>
              Sandbox epoch {arm.sandbox?.epoch ?? "unknown"} · Cleanup{" "}
              {arm.sandbox?.cleanup ?? "unverified"}
            </p>
            <p>
              Sandbox manifest · {arm.sandbox?.slot_manifest ?? "unavailable"}
            </p>
            <p>Sandbox bundle · {arm.sandbox?.slot_bundle ?? "unavailable"}</p>
          </>
        )}
        {arm.receipts?.map((r, i) => (
          <p key={i}>
            {r.model} · {r.prompt_tokens} input tokens · {r.completion_tokens}{" "}
            output tokens · {r.completion_digest}
          </p>
        ))}
        {arm.dispatches.map((d, i) => (
          <p key={i}>
            {d.step} · {d.transport} · {d.request_digest}
          </p>
        ))}
      </details>
    </article>
  );
}

type Props = {
  dataset: Dataset;
  model: string;
  comparison?: Comparison | null;
  revision: number;
  unavailable: boolean;
  busy: boolean;
  run: (reviewed?: string, calls?: number) => Promise<void>;
  refresh: () => Promise<void>;
};
export function PromptComparison({
  dataset,
  model,
  comparison,
  revision,
  unavailable,
  busy,
  run,
  refresh,
}: Props) {
  const [error, setError] = useState("");
  const [waiting, setWaiting] = useState(false);
  const result = useRef<HTMLDivElement>(null);
  const pending = comparison?.status === "running";
  const interrupted = comparison?.status === "interrupted";
  const report =
    comparison?.status === "complete" && !unavailable && !waiting && !error
      ? comparison.report
      : null;
  async function start(reload = false, calls = 0) {
    if (waiting || busy) return;
    if (
      calls &&
      !window.confirm(
        "Send configured and draft prompts, including your guidance and sample data, to OpenAI? Up to " +
          calls +
          " paid calls to " +
          model +
          ". This does not approve or activate the draft.",
      )
    )
      return;
    setError("");
    setWaiting(true);
    try {
      if (reload) await refresh();
      else await run(interrupted ? comparison?.id : undefined, calls);
    } catch (err) {
      setError((err as Error).message);
      if (!reload) {
        try {
          await refresh();
        } catch {
          setError(
            "Could not confirm the latest run. Refresh before retrying.",
          );
        }
      }
    } finally {
      setWaiting(false);
      requestAnimationFrame(() => result.current?.focus());
    }
  }
  return (
    <section className="pc" aria-label="Sandbox comparison">
      <h3>Test the saved draft</h3>
      <p>
        Run the configured prompts twice and the draft once in{" "}
        {dataset.backend === "spanner"
          ? "separate dedicated Spanner sandbox runs with verified cleanup"
          : "separate memory graphs"}
        . The default comparison uses scripted answers without model calls.
        Neither comparison approves or activates a draft.
      </p>
      <details>
        <summary>Fixed sample set · {dataset.version}</summary>
        <p>
          {dataset.examples} events · {dataset.questions.join(" · ")}
        </p>
        <p>
          The sample text above is for preview only. Each run uses the same
          saved examples.
        </p>
        <p>{dataset.digest}</p>
      </details>
      {unavailable && <p>Save your current edits to compare this version.</p>}
      {interrupted && (
        <div role="alert">
          <p>
            Draft {comparison?.revision} was interrupted. Its results are
            excluded. Review the last recorded steps before starting in clean
            stores.
          </p>
          {!!comparison?.attempts && (
            <p>
              Up to {comparison.attempts} calls may already have been billed.
            </p>
          )}
          {Object.entries(comparison?.progress || {}).map(([name, step]) => (
            <p key={name}>
              {armName[name]} · event {step.event} · {step.phase}
            </p>
          ))}
        </div>
      )}
      <div className="pl-line">
        {!pending && (
          <button
            disabled={busy || waiting || unavailable}
            onClick={() => start()}
          >
            {interrupted
              ? "Reviewed · start fresh"
              : "Compare draft " + revision}
          </button>
        )}
        {dataset.openai_calls > 0 && !pending && !error && (
          <button
            className="wb-secondary"
            disabled={busy || waiting || unavailable}
            onClick={() => start(false, dataset.openai_calls)}
          >
            {interrupted ? "Reviewed · " : ""}Run OpenAI · up to{" "}
            {dataset.openai_calls} paid calls
          </button>
        )}
        {(pending || error) && (
          <button
            className="wb-secondary"
            disabled={busy || waiting}
            onClick={() => start(true)}
          >
            Refresh comparison
          </button>
        )}
        {(pending || waiting) && (
          <span role="status">Checking sandbox runs…</span>
        )}
      </div>
      <div ref={result} tabIndex={-1}>
        {error && <p role="alert">{error}</p>}
        {comparison?.status === "stale" && (
          <p>Previous evidence is out of date. Run a new comparison.</p>
        )}
        {report && (
          <>
            <p role="status">
              Draft {comparison?.revision} ·{" "}
              {report.mode === "openai"
                ? "OpenAI comparison · " + model + "."
                : report.mode === "scripted"
                  ? "Scripted answers cannot establish model quality."
                  : "Simulated responses. No live model evidence."}{" "}
              {!report.baseline_comparable
                ? "Baseline comparison unavailable. Check both runs for incomplete evidence."
                : report.baseline_variance
                  ? "Baseline runs differed. Review the repeat control."
                  : "Both baseline runs agreed."}
            </p>
            {report.baseline_comparable && (
              <p>
                {report.graph_changes
                  ? "Graph or ranked evidence differed."
                  : "Graph and ranked evidence matched across controls."}
              </p>
            )}
            {report.baseline_comparable && !!report.output_changes?.length && (
              <p>
                Different baseline responses ·{" "}
                {report.output_changes.join(", ")}
              </p>
            )}
            <p>{requestChanges(report.arms[0], report.arms[2])}</p>
            <div className="pc-grid">
              <Results mode={report.mode} arm={report.arms[0]} />
              <Results mode={report.mode} arm={report.arms[2]} />
            </div>
            <details>
              <summary>Repeat control and report fingerprint</summary>
              <Results mode={report.mode} arm={report.arms[1]} />
              <p>
                Run by {comparison?.author} · {comparison?.seal}
              </p>
            </details>
          </>
        )}
      </div>
    </section>
  );
}
