# Synthetic statement fixtures

Everything here is synthetic. Names, phone numbers (`010` prefix, unallocated), TRX IDs and passwords are made up.
Each PDF carries a "SYNTHETIC TEST DATA - not a real bKash statement" banner on every page.
Regenerate with `python tests/fixtures/make_statements.py` from `backend/`.

| Fixture | Password | Pages | Rows |
|---|---|---|---|
| `synthetic_statement_rina_4w.pdf` / `.csv` | `01000000001` | 2 | 33 |
| `synthetic_statement_moriom_16w.pdf` / `.csv` | `01000000002` | 5 | 112 |
| `synthetic_statement_balance_break.pdf` / `.csv` | none | 2 | 33 |

`synthetic_statement_balance_break` has the same rows as the Rina fixture, except row 5 (overall, 0-based, so page 1 row 5)
prints a balance 10.00 taka too high. That is the deliberate break the parser's balance check must catch.
