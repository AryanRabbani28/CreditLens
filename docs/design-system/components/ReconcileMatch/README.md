# ReconcileMatch

One candidate match between a ledger entry and a digital record, side by side, with the match score and the clues used.

**Provide:** `match` (`{score, reasons, digital, ledger}`), `onDecide('confirmed' | 'rejected' | 'skipped')`, `onUndo`, `onOpenRow`, `onOpenPhoto`.

- Nothing is auto-merged. Confirm duplicate (filled) · Not a duplicate (gray) · Skip (plain); the last action can be undone.
- Reasons are concrete: "Same amount (BDT 1,500)", "Same date", "Same direction".
