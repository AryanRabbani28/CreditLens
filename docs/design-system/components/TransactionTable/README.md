# TransactionTable

Transactions with masked description, signed amount, category with confidence and reason, flags and provenance.

**Provide:** `rows` (Transaction[] from the API), `onOpen(t)` to open the drawer on the statement row, optional `activeId`.

- Confidence reads "High · 0.91", "Medium · 0.77", "Low · 0.58" (low gets amber).
- Corrections replace the reason with "Corrected by officer from Transfer to Business income" and add the pencil badge.
- Flags: possible lender payment, balance inconsistency, possible duplicate. Each has an icon and words.
