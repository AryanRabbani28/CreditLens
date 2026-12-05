# Fixtures

Synthetic data for the static mockup and the Demo Day mock fallback (`NEXT_PUBLIC_DATA_SOURCE=mock`). Shapes follow FRONTEND.md §8.2 and `components/src/fixtures.ts`.

- `portfolio.json` — eight seeded borrowers covering every status at least once.
- `rina.json` — one borrower end to end: weekly cash flow, transactions, statement page rows with boxes and PII boxes, ledger entries with markers, the 6,350 + 5,000 − 1,500 = 9,850 reconciliation, forecast quantiles, the affordability steps ending at BDT 1,500, rigid vs fitted schedules (4 → 1 pressure weeks, same total), the Bangla alert, "What changed" lines and a Passport share.

Every value is pre-computed: the frontend only displays it. Names are invented; phone numbers use the unallocated 010 prefix; `synthetic: true` is set on every record.
