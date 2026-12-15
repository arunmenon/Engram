import { useState } from "react";
import type { Draft, OntologyGroup } from "./types";

export function OntologyReview({
  draft,
  disabled,
  confirmed,
  onConfirm,
  onEditing,
  onSave,
  onRestore,
}: {
  draft: Draft;
  disabled: boolean;
  confirmed: boolean;
  onConfirm: (value: boolean) => void;
  onEditing: (value: boolean) => void;
  onSave: (groups: OntologyGroup[]) => void;
  onRestore: () => void;
}) {
  const [items, setItems] = useState<OntologyGroup[] | null>(null);
  const data = draft.group_review;
  const pack = draft.proposal?.pack;
  if (!pack || !data || draft.journey || draft.proposal_stale) return null;
  const names = Object.keys(pack.types?.nodes || {});
  const sources = draft.content.sources;
  if (!names.length || !sources.length) return null;
  const groups = data.groups;
  const start = () => {
    onConfirm(false);
    onEditing(true);
    setItems(
      groups.length
        ? groups.map((g) => ({
            ...g,
            entities: g.entities.filter((n) => names.includes(n)),
            source_ids: g.source_ids.filter((id) =>
              sources.some((s) => s.id === id),
            ),
          }))
        : [
            {
              id: crypto.randomUUID(),
              name: pack.pack.name,
              reason: "All sources contribute to this pack.",
              entities: names,
              source_ids: sources.map((s) => s.id),
            },
          ],
    );
  };
  const change = (i: number, update: Partial<OntologyGroup>) =>
    setItems(
      items!.map((g, j) =>
        i === j
          ? { ...g, ...update, reason: "Assignments reviewed by the operator." }
          : g,
      ),
    );
  const edit = (
    i: number,
    field: "source_ids" | "entities",
    key: string,
    checked: boolean,
  ) => {
    const list = items![i][field];
    change(i, {
      [field]: checked ? [...list, key] : list.filter((k) => k !== key),
    });
  };
  const label = (id: string) =>
    groups.find((g) => g.id === id)?.name || data.prior_names[id] || id;
  const merge = (i: number, target: string) => {
    const from = items![i];
    setItems(
      items!
        .filter((_, j) => i !== j)
        .map((g) =>
          g.id !== target
            ? g
            : {
                ...g,
                reason: "Merged by the operator.",
                entities: [...new Set([...g.entities, ...from.entities])],
                source_ids: [...new Set([...g.source_ids, ...from.source_ids])],
              },
        ),
    );
  };
  const invalid =
    items &&
    (items.some(
      (g) => !g.name.trim() || !g.source_ids.length || !g.entities.length,
    ) ||
      names.some(
        (n) => items.filter((g) => g.entities.includes(n)).length !== 1,
      ) ||
      sources.some((s) => !items.some((g) => g.source_ids.includes(s.id))));
  return (
    <section
      className="wb-card"
      aria-label="Ontology assignments"
      style={{ overflowWrap: "anywhere" }}
    >
      {groups.length > 0 && (
        <>
          <h2>Ontologies in this pack</h2>
          {groups.map((g, i) => {
            const coverage = data.coverage[i];
            return (
              <div key={i}>
                <h3>{g.name}</h3>
                <p>{g.reason}</p>
                <p>Definitions · {g.entities.join(", ")}</p>
                <p>
                  Sources ·{" "}
                  {g.source_ids
                    .map((id) => sources.find((s) => s.id === id)?.name || id)
                    .join(", ")}
                </p>
                <p>
                  {coverage.questions.length
                    ? coverage.questions
                        .map((id) => {
                          const score = coverage.results.find(
                            (r) => r.id === id,
                          )?.f1;
                          return (
                            (draft.content.questions.find((q) => q.id === id)
                              ?.query || id) +
                            (score == null
                              ? " (untested)"
                              : " (F1 " + score + ")")
                          );
                        })
                        .join(" · ")
                    : "No linked questions yet."}
                </p>
              </div>
            );
          })}
          {data.links.map((l, i) => (
            <p key={i}>
              {label(l.source)} ({l.start}) → {l.edge} → {label(l.target)} (
              {l.end})
            </p>
          ))}
          {draft.group_snapshot &&
            Object.entries(data.changes).map(([k, values]) =>
              values.length ? (
                <p key={k}>
                  {k.replace("_", " ")} ·{" "}
                  {values
                    .map((v) =>
                      typeof v === "string"
                        ? label(v)
                        : v.start + " → " + v.edge + " → " + v.end,
                    )
                    .join(", ")}
                </p>
              ) : null,
            )}
          {data.affected_questions.length > 0 && draft.group_snapshot && (
            <p>Recheck · {data.affected_questions.join(", ")}</p>
          )}
          {[...data.problems, ...data.warnings].map((msg, i) => (
            <p key={i} role="alert">
              {msg}
            </p>
          ))}
        </>
      )}
      {!items ? (
        <>
          <button
            type="button"
            className="wb-secondary"
            disabled={disabled}
            onClick={start}
          >
            {groups.length ? "Edit assignments" : "Organize into ontologies"}
          </button>
          {draft.group_snapshot && draft.group_snapshot < draft.revision && (
            <button
              type="button"
              className="wb-secondary"
              disabled={disabled}
              onClick={() => {
                if (
                  window.confirm(
                    "Replace this draft with revision " +
                      draft.group_snapshot +
                      "? This clears test results and resets external access to local only.",
                  )
                )
                  onRestore();
              }}
            >
              Restore revision {draft.group_snapshot}
            </button>
          )}
          {(groups.length > 1 || data.warnings.length > 0) && (
            <label>
              <input
                type="checkbox"
                checked={confirmed}
                disabled={disabled}
                onChange={(e) => onConfirm(e.target.checked)}
              />
              I confirmed these assignments and links
            </label>
          )}
        </>
      ) : (
        <fieldset disabled={disabled}>
          <legend>Edit assignments</legend>
          <p>
            Share sources freely. Assign each definition once. Saving
            recalculates links and clears previous test results.
          </p>
          {items.map((g, i) => (
            <fieldset key={i}>
              <legend>{g.name || "New ontology"}</legend>
              <label>
                Ontology name
                <input
                  maxLength={100}
                  value={g.name}
                  onChange={(e) => change(i, { name: e.target.value })}
                />
              </label>
              <strong>Sources</strong>
              {sources.map((s) => (
                <label key={s.id}>
                  <input
                    type="checkbox"
                    checked={g.source_ids.includes(s.id)}
                    onChange={(e) =>
                      edit(i, "source_ids", s.id, e.target.checked)
                    }
                  />
                  {s.name}
                </label>
              ))}
              <strong>Definitions</strong>
              {names.map((n) => (
                <label key={n}>
                  <input
                    type="checkbox"
                    checked={g.entities.includes(n)}
                    onChange={(e) => edit(i, "entities", n, e.target.checked)}
                  />
                  {n}
                </label>
              ))}
              {items.length > 1 && (
                <label>
                  Merge into
                  <select value="" onChange={(e) => merge(i, e.target.value)}>
                    <option disabled value="">
                      Choose another ontology
                    </option>
                    {items
                      .filter((_, j) => j !== i)
                      .map((t) => (
                        <option key={t.id} value={t.id}>
                          {t.name}
                        </option>
                      ))}
                  </select>
                </label>
              )}
            </fieldset>
          ))}
          <button
            type="button"
            disabled={items.length >= 40}
            onClick={() =>
              setItems([
                ...items,
                {
                  id: crypto.randomUUID(),
                  name: "",
                  entities: [],
                  source_ids: [],
                  reason: "Created by the operator.",
                },
              ])
            }
          >
            Add or split ontology
          </button>
          {invalid && (
            <p role="status">
              Give each ontology a name, evidence and definitions. Cover all
              sources and assign each definition once.
            </p>
          )}
          <button
            type="button"
            disabled={!!invalid}
            onClick={() => onSave(items)}
          >
            Save assignments
          </button>
          <button
            type="button"
            onClick={() => {
              setItems(null);
              onEditing(false);
            }}
          >
            Cancel edits
          </button>
        </fieldset>
      )}
    </section>
  );
}
