import { useEffect, useState } from "react";
import { sourceRecord } from "./intake";
import type { Draft, Question } from "./types";

interface Example {
  source_id: string;
  record: number;
  nodes: string[];
  question: Question;
}
interface Suggestions {
  revision: number;
  cases: Example[];
  exclusions: { node: string; source_id: string; record: number }[];
  issues: string[];
  preview: { description?: string; schema?: object; synthetic?: object };
}
export function Guidance({
  draft,
  intake,
  load,
  disabled,
  run,
  edit,
}: {
  draft: Draft;
  intake: boolean;
  load: () => Promise<Suggestions>;
  disabled: boolean;
  run: (ids: string[], negative: string[]) => void;
  edit: (examples: Example[]) => void;
}) {
  const [data, setData] = useState<Suggestions>();
  const [error, setError] = useState(false);
  const [negative, setNegative] = useState<string[]>([]);
  const [excluded, setExcluded] = useState<string[]>([]);
  useEffect(() => {
    let active = true;
    load()
      .then((value) => {
        if (active && value.revision === draft.revision) setData(value);
      })
      .catch(() => {
        if (active) setError(true);
      });
    return () => {
      active = false;
    };
  }, [draft.id, draft.revision]);
  if (error)
    return (
      <p role="status">
        Suggestions are unavailable. You can still review your inputs manually.
      </p>
    );
  if (!data) return null;
  const { preview, issues } = data;
  if (intake) {
    if (!preview.description && !preview.schema && !preview.synthetic)
      return null;
    return (
      <section className="wb-card">
        <h2>What your inputs suggest</h2>
        <p>
          Local preview only. Confirm the process with your team before testing.
        </p>
        {preview.description && <p>{preview.description}</p>}
        {preview.schema && (
          <details>
            <summary>Possible fields from your samples</summary>
            <p>
              These are observed types. A real schema is still needed to confirm
              the rules.
            </p>
            <pre>{JSON.stringify(preview.schema, null, 2)}</pre>
          </details>
        )}
        {preview.synthetic && (
          <details>
            <summary>Illustrative example from the schema</summary>
            <p>
              Synthetic data. Add a representative event to test real behavior.
            </p>
            <pre>{JSON.stringify(preview.synthetic, null, 2)}</pre>
          </details>
        )}
      </section>
    );
  }
  function evidence(id: string, row: number) {
    const source = draft.content.sources.find((s) => s.id === id);
    const item = source && sourceRecord(source.text, row);
    if (!source || !item)
      return (
        <p role="alert">Check the source before confirming this answer.</p>
      );
    return (
      <details>
        <summary>
          View {source.name}, example {row}
        </summary>
        <pre>{JSON.stringify(item, null, 2)}</pre>
      </details>
    );
  }
  const examples = data.cases.filter(
    (c) => !draft.content.questions.some((q) => q.id === c.question.id),
  );
  if (!examples.length && !issues.length) return null;
  const selected = examples.filter((c) => !excluded.includes(c.question.id));
  const missingRecord = selected.some((c) => {
    const source = draft.content.sources.find((s) => s.id === c.source_id);
    return !source || !sourceRecord(source.text, c.record);
  });
  const blocked = !draft.review?.pack_accepted || !draft.validation?.passed;
  return (
    <section className="wb-card">
      <h2>Check these answers against your examples</h2>
      <p>
        Choose the answers and records you expect. The test will compare them
        with what Engram finds.
      </p>
      {issues.map((issue, i) => (
        <p key={i} className="wb-warning">
          {issue}
        </p>
      ))}
      {examples.map(({ source_id, record, question, nodes }) => (
        <div key={question.id}>
          <label className="wb-checkbox">
            <input
              type="checkbox"
              checked={!excluded.includes(question.id)}
              onChange={(e) =>
                setExcluded(
                  e.target.checked
                    ? excluded.filter((id) => id !== question.id)
                    : [...excluded, question.id],
                )
              }
            />
            {question.query}
          </label>
          <p>
            <strong>Expected answer</strong> {question.expected.join(", ")}
          </p>
          {evidence(source_id, record)}
          <p>Required records: {nodes.join(", ")}.</p>
        </div>
      ))}
      {data.exclusions.map(({ node, source_id, record }) => (
        <label className="wb-checkbox" key={node}>
          <input
            type="checkbox"
            checked={negative.includes(node)}
            onChange={(e) =>
              setNegative(
                e.target.checked
                  ? [...negative, node]
                  : negative.filter((n) => n !== node),
              )
            }
          />
          Verify that {node} is absent.{" "}
          {draft.content.sources.find((s) => s.id === source_id)?.name}, example{" "}
          {record}, explicitly expects rejection.
        </label>
      ))}
      {!!examples.length && (
        <>
          {blocked && (
            <p>
              Review and accept the current pack before running these checks.
            </p>
          )}
          <div className="wb-inline">
            <button
              disabled={
                disabled || blocked || missingRecord || !selected.length
              }
              onClick={() =>
                run(
                  selected.map((c) => c.question.id),
                  negative,
                )
              }
            >
              Confirm and run selected tests
            </button>
            <button
              className="wb-secondary"
              disabled={disabled || !selected.length}
              onClick={() => edit(selected)}
            >
              Edit selected tests first
            </button>
          </div>
        </>
      )}
    </section>
  );
}
