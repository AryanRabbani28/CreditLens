# Evaluation labels and metrics

Ground truth is one CSV row per statement row, with these columns:

`doc_id, page, row, date, description, amount, direction, true_category, duplicate_of`

- `doc_id`: the document the row came from.
- `page`: 1-based page number.
- `row`: 0-based row index within the page (matches the transactions table).
- `date`: ISO `YYYY-MM-DD`.
- `description`: the text as printed. Synthetic statement fixtures use
  `<Transaction Type> | <Transaction Details>` (details unwrapped, single spaces),
  and the parser must produce the same.
- `amount`: taka as a plain decimal with 2 places and no thousands separator (e.g. `69000.00`), always positive.
- `direction`: `in` or `out`.
- `true_category`: one of the ten slugs below.
- `duplicate_of`: `doc_id:page:row` of the row this one duplicates (for example
  the same payment seen in a bKash statement and a ledger). Empty otherwise.

Categories (defined in `app/engine/categories.py`):

- `business_income`: money received for goods or services sold.
- `transfer_in`: money received from a person, not a sale.
- `cash_in`: cash put into the wallet at an agent.
- `loan_disbursement`: loan money paid out to the borrower.
- `business_expense`: stock, rent, transport and other costs of the business.
- `household_expense`: food, bills, school fees and other household costs.
- `loan_repayment`: instalments paid on a loan.
- `transfer_out`: money sent to a person.
- `cash_out`: cash withdrawn at an agent.
- `other`: anything that fits none of the above.

## Where labels live

Real labels live only in `data/private/` (gitignored, never committed).
Synthetic labels live beside their fixtures and are marked synthetic.
Any metric we report says whether it was measured on real or synthetic data.
The model card shows "Evaluation pending" until it has been measured.

## Metrics (`eval/metrics.py`)

- Per-category precision, recall and F1, plus macro F1.
- Reconciliation precision, recall and F1 over duplicate pairs.
