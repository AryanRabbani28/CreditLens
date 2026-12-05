# Switch

iOS switch for an on/off setting that takes effect immediately.

**Provide:** `label`, `checked` + `onChange` (or `defaultChecked`).

- Use for: Show baseline, Privacy mode (in settings), consent toggles that save at once.
- Don't use for choices that need a Save button: use a checkbox in a form.
- The track carries a `control-border` ring when off so it meets 3:1 on every surface.
