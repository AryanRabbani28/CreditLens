"""Evidence helpers: weekly and monthly aggregates over parsed transactions, with source refs.

Plain data in, plain data out. A transaction is a dict with date, amount_paisa, direction, category,
description, document_id, page, row_index and bbox (x0, top, x1, bottom). Amounts are integer paisa.
"""

import calendar
import statistics
from datetime import date, timedelta

from app.engine.affordability import weekly_amount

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


def statement_row_ref(t: dict) -> dict:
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
    return {"paisa": round(sum(t["amount_paisa"] for t in rows) / len(window)), "refs": [statement_row_ref(t) for t in rows]}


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
            refs.append(statement_row_ref(t))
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


def _traced(value, unit, provenance, rows):
    return {"value": value, "unit": unit, "provenance": provenance, "refs": [statement_row_ref(t) for t in rows]}


def _flows(rows: list[dict]) -> dict:
    inn, out = [t for t in rows if t["direction"] == "in"], [t for t in rows if t["direction"] == "out"]
    i, o = sum(t["amount_paisa"] for t in inn), sum(t["amount_paisa"] for t in out)
    return {"inflow": _traced(i, "BDT", "observed", inn), "outflow": _traced(o, "BDT", "observed", out),
            "net": _traced(i - o, "BDT", "observed", inn + out)}


def lean_threshold(weekly_income: list[int]) -> int | None:
    """Paisa: a week below 80% of the median weekly business income is a lean week."""
    return round(0.8 * statistics.median(weekly_income)) if weekly_income else None


def evidence_map(txs: list[dict], declarations: list[dict]) -> dict:
    """Weekly and monthly inflow/outflow, lean weeks and summary figures. Integer paisa, traced values."""
    weeks = _weeks(txs)
    date_from = min((t["date"] for t in txs), default=None)
    date_to = max((t["date"] for t in txs), default=None)
    by_week = {ws: [] for ws in weeks}
    by_month: dict[tuple[int, int], list[dict]] = {}
    for t in txs:
        by_month.setdefault((t["date"].year, t["date"].month), []).append(t)
        ws = t["date"] - timedelta(days=t["date"].weekday())
        if ws in by_week:
            by_week[ws].append(t)

    income = {ws: [t for t in rows if _match(t, "business_income", "in")] for ws, rows in by_week.items()}
    totals = {ws: sum(t["amount_paisa"] for t in rows) for ws, rows in income.items()}
    threshold = lean_threshold(list(totals.values()))
    lean = {ws for ws, v in totals.items() if v < threshold} if totals else set()

    weekly = [{"week_start": ws, **_flows(rows), "lean": ws in lean} for ws, rows in by_week.items()]

    monthly = []
    y, m = (date_from.year, date_from.month) if txs else (0, 1)
    while txs and (y, m) <= (date_to.year, date_to.month):
        if date(y, m, 1) >= date_from and date(y, m, calendar.monthrange(y, m)[1]) <= date_to:
            monthly.append({"month_start": date(y, m, 1), **_flows(by_month.get((y, m), []))})
        y, m = (y, m + 1) if m < 12 else (y + 1, 1)

    all_income = [t for rows in income.values() for t in rows]
    mean = sum(totals.values()) / len(totals) if totals else None
    summary = {"avg_weekly_income": None, "volatility": None, "lean_weeks": None, "obligations": None}
    if weeks:
        summary["avg_weekly_income"] = _traced(round(mean), "BDT", "observed", all_income)
        summary["lean_weeks"] = _traced(len(lean), "weeks", "inferred", [t for ws in lean for t in income[ws]])
    if len(weeks) >= 2 and mean:
        vol = round(statistics.pstdev(totals.values()) / mean * 100, 1)
        summary["volatility"] = _traced(vol, "percent", "inferred", all_income)
    if instalments := observed_instalments(txs, False):
        summary["obligations"] = {"value": instalments[0]["weekly_paisa"], "unit": "BDT", "provenance": "observed",
                                  "refs": instalments[0]["refs"]}

    observed = round(mean) if mean else 0
    declared = sum(weekly_amount(d) for d in declarations if d["kind"] == "other_income")
    # ponytail: no "unknown" share until ledger data exists; it needs the halkhata entries
    coverage = None if observed + declared == 0 else {
        "observed": round(observed / (observed + declared), 3), "declared": round(declared / (observed + declared), 3)}

    return {"date_from": date_from, "date_to": date_to, "weeks_of_records": len(weeks), "weekly": weekly,
            "lean_threshold": threshold, "monthly": monthly, "summary": summary, "coverage": coverage}
