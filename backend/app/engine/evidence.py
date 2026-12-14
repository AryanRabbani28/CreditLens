"""Evidence helpers: weekly and monthly aggregates over parsed transactions, with source refs.

Plain data in, plain data out. A transaction is a dict with date, amount_paisa, direction, category,
description, document_id, page, row_index and bbox (x0, top, x1, bottom). Amounts are integer paisa.
"""

import calendar
from datetime import date, timedelta

LOOKBACK_WEEKS = 8


def _weeks(txs: list[dict]) -> list[date]:
    """Mondays of the complete Monday-Sunday weeks inside the range of all transactions."""
    if not txs:
        return []
    first, last = min(t["date"] for t in txs), max(t["date"] for t in txs)
    start = first + timedelta(days=-first.weekday() % 7)  # first Monday on or after the earliest date
    end = last - timedelta(days=(last.weekday() + 1) % 7)  # last Sunday on or before the latest date
    out = []
    while start + timedelta(days=6) <= end:
        out.append(start)
        start += timedelta(weeks=1)
    return out


def _ref(t: dict) -> dict:
    return {"kind": "statement_row", "documentId": t["document_id"], "page": t["page"],
            "rowIndex": t["row_index"], "bbox": list(t["bbox"])}


def _match(t: dict, category: str, direction: str) -> bool:
    return t["category"] == category and t["direction"] == direction


def weekly_series(txs: list[dict], category: str = "business_income", direction: str = "in") -> list[tuple[date, int]]:
    weeks = _weeks(txs)
    totals = dict.fromkeys(weeks, 0)
    for t in txs:
        ws = t["date"] - timedelta(days=t["date"].weekday())
        if ws in totals and _match(t, category, direction):
            totals[ws] += t["amount_paisa"]
    return list(totals.items())


def weekly_mean(txs: list[dict], category: str, direction: str, last_weeks: int = LOOKBACK_WEEKS) -> dict | None:
    window = set(_weeks(txs)[-last_weeks:])
    rows = [t for t in txs if t["date"] - timedelta(days=t["date"].weekday()) in window and _match(t, category, direction)]
    if not rows:
        return None
    return {"paisa": round(sum(t["amount_paisa"] for t in rows) / len(window)), "refs": [_ref(t) for t in rows]}


def monthly_remittances(txs: list[dict], months: int = 4) -> tuple[list[int], list[dict]]:
    if not txs:
        return [], []
    latest = max(t["date"] for t in txs)
    y, m = latest.year, latest.month
    if latest.day != calendar.monthrange(y, m)[1]:  # the latest month is still running
        y, m = (y, m - 1) if m > 1 else (y - 1, 12)
    keys = []
    for _ in range(months):
        keys.append((y, m))
        y, m = (y, m - 1) if m > 1 else (y - 1, 12)
    keys.reverse()
    totals = dict.fromkeys(keys, 0)
    refs = []
    for t in txs:
        k = (t["date"].year, t["date"].month)
        if k in totals and t["direction"] == "in" and t["description"].startswith("Remittance Received"):
            totals[k] += t["amount_paisa"]
            refs.append(_ref(t))
    return list(totals.values()), refs


def observed_instalments(txs: list[dict], has_declared_obligations: bool) -> list[dict]:
    # ponytail: observed lender rows aren't matched to declared lenders yet, so with any declaration we trust
    # the declarations to avoid double counting; the reconciliation slice links them
    if has_declared_obligations:
        return []
    m = weekly_mean(txs, "loan_repayment", "out")
    if m is None:
        return []
    return [{"lender": "Observed lender payments", "weekly_paisa": m["paisa"], "refs": m["refs"]}]
