import { useLayoutEffect, useRef } from "react";
import "./teach-engram.css";

const rule = "Save a decision only when it was approved.";
const messages = [
  "The team proposed moving the weekly review to Friday.",
  "The team approved moving the weekly review to Friday.",
];
const questions = {
  look: "Did Engram get this right?",
  fix: "What went wrong?",
  details: "Which details should change?",
  other: "What should Engram do differently?",
  edit: "Say it in your own words",
  check: "Review your rule",
  saved: "Saved, not live yet",
  done: "Nothing to fix",
};
type Page = keyof typeof questions;
type Choice = "preset" | "details" | "other";
export type Lesson = {
  page: Page;
  example: 0 | 1;
  choice: Choice;
  lastEdited?: Choice;
  rules: Record<Choice, string>;
};
export const start: Lesson = {
  page: "look",
  example: 0,
  choice: "preset",
  rules: { preset: rule, details: "", other: "" },
};

function Illustration({ known }: { known: boolean }) {
  return (
    <>
      <p className="teach-warning">
        Example only. Engram has not run this rule.
      </p>
      {!known && (
        <p>
          We can’t show what this wording would change. Review your rule before
          saving.
        </p>
      )}
      {messages.map((message, index) => {
        const changed = known && index === 0;
        return (
          <div key={message} className={changed ? "result changed" : "result"}>
            <div className="summary">
              <span>{message}</span>
              <b>{known ? (changed ? "Changed" : "No change") : "Not run"}</b>
            </div>
            <div className="change">
              <div>
                <small>Before</small>Saved as a decision
              </div>
              <span aria-hidden="true">→</span>
              <div>
                <small>After</small>
                {known
                  ? changed
                    ? "Not saved"
                    : "Saved as a decision"
                  : "Unknown"}
              </div>
            </div>
          </div>
        );
      })}
    </>
  );
}

export function TeachEngram({
  lesson,
  setLesson,
  busy,
  error,
  existing,
  save,
  warning,
  openTest,
}: {
  lesson: Lesson;
  setLesson: (next: Lesson) => void;
  busy: boolean;
  error: string;
  existing: string;
  save: (text: string) => void;
  warning: string | null;
  openTest?: () => void;
}) {
  const { page, example, choice, rules } = lesson;
  const value = rules[choice];
  const candidates: (Choice | undefined)[] = [
    lesson.lastEdited,
    choice,
    "details",
    "other",
    "preset",
  ];
  const resume = candidates.find(
    (key): key is Choice =>
      !!key && !!rules[key].trim() && rules[key] !== start.rules[key],
  );
  const heading = useRef<HTMLHeadingElement>(null);
  const step =
    page === "look"
      ? 1
      : page === "fix" || page === "details" || page === "other"
        ? 2
        : page === "check" || page === "edit"
          ? 3
          : 0;
  useLayoutEffect(() => {
    const node = heading.current;
    node?.closest("dialog")?.scrollTo(0, 0);
    node?.focus({ preventScroll: true });
  }, [page, example]);
  const go = (page: Page, patch: Partial<Lesson> = {}) =>
    setLesson({ ...lesson, ...patch, page });
  const back = (to: Page) => (
    <button className="back" onClick={() => go(to)}>
      Back
    </button>
  );
  return (
    <div className={step ? "teach" : "teach finished"}>
      {!!step && (
        <aside aria-label="The example">
          <h3>Built-in example {example + 1} of 2</h3>
          <small>Team message</small>
          <p>{messages[example]}</p>
          <div className="arrow" aria-hidden="true">
            ↓
          </div>
          <small>Example of what Engram might save</small>
          <p>Decision: the weekly review moves to Friday.</p>
        </aside>
      )}
      <div className="lesson">
        {!!step && (
          <ol aria-label="Progress">
            {["Look", "Fix", "Check"].map((name, i) => (
              <li
                key={name}
                aria-current={step === i + 1 ? "step" : undefined}
                className={i + 1 < step ? "done" : ""}
              >
                {i + 1}. {name}
              </li>
            ))}
          </ol>
        )}
        <h3 tabIndex={-1} ref={heading}>
          {questions[page]}
        </h3>
        {page === "look" && (
          <>
            <p>
              Engram reads your team’s messages and saves the decisions it
              finds.
            </p>
            <div className="actions">
              <button
                onClick={() =>
                  example === 0 ? go("look", { example: 1 }) : go("done")
                }
              >
                Yes
              </button>
              <button onClick={() => go("fix")}>No, fix it</button>
              {example === 1 && (
                <button
                  className="back"
                  onClick={() => go("look", { example: 0 })}
                >
                  Back
                </button>
              )}
            </div>
            {resume && (
              <button
                className="back"
                onClick={() => go("edit", { choice: resume })}
              >
                Resume your rule
              </button>
            )}
          </>
        )}
        {page === "fix" && (
          <>
            {example === 0 && (
              <button
                className="choice"
                onClick={() =>
                  go("check", {
                    choice: "preset",
                    rules: rules.preset.trim()
                      ? rules
                      : { ...rules, preset: rule },
                  })
                }
              >
                It was not a decision yet
              </button>
            )}
            <button
              className="choice"
              onClick={() => go("details", { choice: "details" })}
            >
              It saved the wrong details
            </button>
            <button
              className="choice"
              onClick={() => go("other", { choice: "other" })}
            >
              Something else
            </button>
            {back("look")}
          </>
        )}
        {(page === "edit" || page === "details" || page === "other") && (
          <>
            <label>
              Describe the problem and what Engram should do instead. Your words
              become the rule.
              <textarea
                value={value}
                maxLength={8192}
                onChange={(e) =>
                  setLesson({
                    ...lesson,
                    lastEdited: choice,
                    rules: { ...rules, [choice]: e.target.value },
                  })
                }
              />
            </label>
            <div className="actions">
              <button
                className="primary"
                disabled={!value.trim()}
                onClick={() => go("check")}
              >
                Review rule
              </button>
              {back(page === "edit" && value.trim() ? "check" : "fix")}
            </div>
          </>
        )}
        {page === "check" && (
          <>
            {existing && (
              <>
                <small>Existing instructions</small>
                <p className="rule">{existing}</p>
              </>
            )}
            <small>{existing ? "Rule to add" : "New rule"}</small>
            <p className="rule">{value.trim()}</p>
            {existing && (
              <p>
                Both will be saved together. If they disagree, edit the existing
                instructions in Advanced first.
              </p>
            )}
            <Illustration known={!existing && value.trim() === rule} />
            <div className="actions">
              <button
                disabled={busy || !value.trim()}
                className="primary"
                onClick={() => save(value.trim())}
              >
                {busy ? "Saving…" : "Save draft"}
              </button>
              <button disabled={busy} onClick={() => go("edit")}>
                Change the rule
              </button>
              <button
                disabled={busy}
                className="back"
                onClick={() => go("fix")}
              >
                Back
              </button>
            </div>
          </>
        )}
        {page === "saved" && (
          <>
            <p>
              Before this goes live, the draft must pass a live comparison on
              Spanner. A different tenant administrator must approve it.
              Activation is a separate step.
            </p>
            {warning && <p className="teach-warning">{warning}</p>}
            {openTest && (
              <button className="back" onClick={openTest}>
                View comparison options
              </button>
            )}
          </>
        )}
        {page === "done" && (
          <p>You accepted both examples. No changes were saved.</p>
        )}
        {!step && (
          <button
            onClick={() =>
              setLesson(
                page === "saved"
                  ? start
                  : { ...lesson, page: "look", example: 0 },
              )
            }
          >
            Look at another example
          </button>
        )}
        {error && <p role="alert">{error}</p>}
      </div>
    </div>
  );
}
