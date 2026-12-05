# AffordabilityWaterfall

Floating bars from conservative income (P25) through expenses, instalments and buffer to the recommended maximum instalment.

**Provide:** `steps` (WaterfallStep[] in order: start, minus…, subtotal, cap, result), `onOpen(step)`, `activeKey`, `lang`.

- Every value is a TracedFigure. The result row is tinted and is the screen's hero figure.
- The policy cap is an outlined, hatched bar: a limit, not money.
- Insufficient evidence replaces the whole waterfall with a Banner: "Insufficient evidence to estimate repayment capacity." plus what is missing.
