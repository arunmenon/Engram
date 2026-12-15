import { useState } from "react";
import type { Capabilities, Content, PackPin, FieldRule } from "./types";

type Catalog = NonNullable<Capabilities["pack_catalog"]>;
type Props = {
  content: Content;
  patch: (values: Partial<Content>) => void;
  disabled: boolean;
};
export function Reuse({ catalog, ...props }: Props & { catalog?: Catalog }) {
  return (
    <section aria-label="Reuse existing ontology packs">
      <h3>Reuse existing ontology packs (optional)</h3>
      <p>Start with a shared template. Changes stay in this draft.</p>
      {catalog?.map((pack) => (
        <Choice key={pack.name} {...props} pack={pack} />
      )) ?? <p>Catalog unavailable. Saved selections are preserved.</p>}
    </section>
  );
}
function Choice({
  content,
  patch,
  pack,
  disabled,
}: Props & { pack: Catalog[number] }) {
  const { name, version, digest } = pack;
  const selected = content.existing_packs.includes(name);
  const pin = content.pack_pins?.[name];
  const conflict = pin && (pin.digest !== digest || pin.version !== version);
  const base = { version, digest, required_fields: [] };
  const rules = pin?.required_fields || [];
  const [edit, setEdit] = useState(!!rules.length);
  const [request, setRequest] = useState("");
  const [filter, setFilter] = useState("");
  const update = (next?: PackPin) => {
    const pins = { ...content.pack_pins };
    if (next) pins[name] = next;
    else delete pins[name];
    patch({
      existing_packs: next
        ? selected
          ? content.existing_packs
          : [...content.existing_packs, name]
        : content.existing_packs.filter((x) => x !== name),
      pack_pins: pins,
    });
  };
  const matches = (a: FieldRule, b: FieldRule) =>
    a.event === b.event && a.field === b.field;
  const candidates =
    pack.fields?.filter(
      (f) =>
        !f.required &&
        !rules.some((r) => matches(r, f)) &&
        (!filter ||
          (!/\b(optional|never|not|remove|ignore|disable)\b/i.test(filter) &&
            (
              " " +
              filter
                .toLowerCase()
                .split(/[^a-z0-9]+/)
                .join(" ") +
              " "
            ).includes(" " + f.field.toLowerCase().replace(/_/g, " ") + " "))),
    ) || [];
  return (
    <fieldset
      disabled={disabled}
      style={{ minWidth: 0, overflowWrap: "anywhere" }}
    >
      <label className="wb-checkbox">
        <input
          type="checkbox"
          checked={selected}
          disabled={!digest}
          onChange={(e) => {
            update(e.target.checked ? base : undefined);
            setEdit(false);
            setFilter("");
            setRequest("");
          }}
        />
        Reuse {name} {version}
      </label>
      <p>{pack.description}</p>
      {selected && (
        <>
          <details>
            <summary>Inherited definitions</summary>
            <p>
              {pack.entities?.join(", ")} · {pack.relationships?.join(", ")}
            </p>
            <p>Requires {pack.requires.join(", ")}</p>
            {pack.fields?.map((f) => (
              <p key={f.event + "/" + f.field}>
                {f.event} · {f.field} ({f.kind},{" "}
                {f.required ? "required" : "optional"})
              </p>
            ))}
          </details>
          {rules.map((r) => (
            <p key={r.event + "/" + r.field}>
              {r.event} · {r.field} · optional → required
              {!conflict && (
                <button
                  type="button"
                  className="wb-secondary"
                  onClick={() =>
                    update({
                      ...base,
                      required_fields: rules.filter((x) => !matches(x, r)),
                    })
                  }
                >
                  Undo {r.field}
                </button>
              )}
            </p>
          ))}
          {conflict ? (
            <div role="alert">
              The shared template changed. Saved {pin.version} (
              {pin.digest.slice(0, 8)}) · current {version} (
              {digest.slice(0, 8)}).
              {rules.map((rule) => {
                const field = pack.fields.find((f) => matches(f, rule));
                return (
                  <p key={rule.event + "/" + rule.field}>
                    {rule.event} · {rule.field} ·{" "}
                    {field
                      ? field.required
                        ? "now required by the template"
                        : "still optional in the template"
                      : "no longer available"}
                  </p>
                );
              })}
              Review the definitions and reapply compatible changes before
              testing.
              <button
                type="button"
                onClick={() => {
                  if (
                    window.confirm(
                      "Clear these choices and start again with the displayed version?",
                    )
                  )
                    update(base);
                }}
              >
                Start from {version}
              </button>
            </div>
          ) : (
            <>
              {!pin && (
                <button type="button" onClick={() => update(base)}>
                  Pin {version} for reuse
                </button>
              )}
              {rules.length > 0 ? (
                <>
                  <p>
                    Producers missing these fields will fail admission. Check
                    downstream consumers and rerun samples. Existing records
                    stay unchanged.
                  </p>
                  <button
                    type="button"
                    onClick={() => {
                      update(base);
                      setFilter("");
                      setEdit(false);
                    }}
                  >
                    Reset {name}
                  </button>
                </>
              ) : (
                <p>Reusing unchanged</p>
              )}
              {!edit ? (
                <button
                  type="button"
                  className="wb-secondary"
                  onClick={() => setEdit(true)}
                >
                  Customize {name}
                </button>
              ) : (
                <div style={{ display: "grid", gap: "8px" }}>
                  <p>
                    Choose optional fields to require. Add new concepts in the
                    draft. Identity and relationship changes need a migration
                    review.
                  </p>
                  <label>
                    Find fields to require in {name}
                    <input
                      value={request}
                      onChange={(e) => setRequest(e.target.value)}
                      placeholder="Require industry"
                    />
                  </label>
                  <button
                    type="button"
                    style={{ margin: "8px 8px 8px 0" }}
                    onClick={() => setFilter(request.trim())}
                  >
                    Review suggestions
                  </button>
                  {filter && (
                    <button
                      type="button"
                      onClick={() => {
                        setFilter("");
                        setRequest("");
                      }}
                    >
                      Dismiss suggestions
                    </button>
                  )}
                  {!candidates.length && <p>No matching optional fields.</p>}
                  {candidates.map(({ event, field }) => (
                    <div key={event + "/" + field}>
                      <button
                        type="button"
                        className="wb-secondary"
                        onClick={() =>
                          update({
                            ...base,
                            required_fields: [...rules, { event, field }],
                          })
                        }
                      >
                        Require {field} on {event}
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </>
          )}
        </>
      )}
    </fieldset>
  );
}
