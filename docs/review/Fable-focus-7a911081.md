**Verdict: the original focus failure is fixed, but I'd fix one medium-severity focus regression before sign-off.** This was a static review of the pasted diff and source. I ran nothing and didn't check the paste against the SHA.

## Finding
**Medium: a leftover "Removed" notice takes focus away from validation errors.** The early-return validation paths in `perform()` call `setError` without clearing `notice`. The effect checks `Removed ` before `error`, so focus goes to the step button instead of the error.

To reproduce:
1. Add a blank example or term to an available step.
2. Remove the retired step.
3. Select Save draft.

A blank sample question followed by Preview does the same. Before this change, removal left `notice` empty, so focus went to the feedback area. The error still renders as `role="alert"`, but at narrow widths it may be offscreen for sighted keyboard users.

**Fix:** call `setNotice("")` alongside `setError` in both validation branches. This also clears the outdated removal message. Add a test for the sequence above.

## What looks correct
- **Focus:** the target button stays mounted and is enabled whenever Remove is enabled. Focus moves after commit, and later step selection doesn't trigger it again.
- **Selection:** dropping `select(0)` keeps the user's current step, which is an improvement.
- **Live region:** the status container exists before its text changes, and I see no duplicate removal message. Removing several scopes produces a distinct message for each.
- **Save:** a valid save clears the removal notice, then focuses the save feedback.

## Minor, non-blocking
- `ref` and `aria-pressed` use `selected === i`, while `scope` falls back to the first item. An out-of-range selection would leave no focus target. This looks hard to reach alongside a removal, but comparing against `scope` would be safer.
- With several retired scopes, focus moves past the remaining Remove buttons, so keyboard users must Shift+Tab back.

## Limitations
- **Browser coverage:** your reported Chrome pass at 640px covers one injected PDLC retired scope with the first step selected. It doesn't cover a non-first selection, multiple removals or the validation sequence.
- **Procurement:** it shares the editor logic, so both the fix and the regression should apply, but it wasn't exercised.
- **Assistive technology:** the status text and focus change happen together, so a screen reader could delay, interrupt or drop the message. The DOM assertion doesn't prove it is announced.
- **Styling:** focus indicator visibility wasn't assessed because the CSS wasn't included.
