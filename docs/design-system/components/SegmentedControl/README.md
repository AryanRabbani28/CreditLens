# SegmentedControl

Apple segmented control with a sliding thumb, for switching views of the same content.

**Provide:** `options` (`{value, label, icon?}`), `label` (accessible group name), `value` + `onChange` (or `defaultValue`), optional `size`, `block`.

- Use for: Weekly / Monthly, EN / বাংলা, All / Alerts / Stale, Both / Rigid / Fitted, link expiry, zoom.
- 2–4 short options. More than four, or options that navigate: use the sidebar or tabs.
- Arrow keys move the selection; the thumb springs (`--ease-spring`, 240ms) and respects reduced motion.
