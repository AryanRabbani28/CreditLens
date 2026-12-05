# CashFlowChart

Weekly inflows above and outflows below one zero baseline, lean weeks shaded, the existing instalment hatched inside each outflow bar.

**Provide:** `data` (`{weekStart, inflow, outflow, lean, label?}`), optional `obligations`, `onSelect`, `height`.

- Inflow = `chart-in`, outflow = `chart-out` (validated for colour-vision deficiency). Lean weeks: `warning-tint` band plus the legend; "Lean" labels appear when bars are wide enough.
- Hover shows In / Out / Net; "View as table" gives the accessible alternative.
- In the app, rebuild with Recharts `BarChart` (stackOffset="sign", `ReferenceArea` for lean weeks) using the same tokens; see claude-code.md.
