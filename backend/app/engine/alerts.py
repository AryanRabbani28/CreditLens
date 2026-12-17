"""Alert rules: plain data in, plain data out.

Each rule returns an alert dict (type, triggered_at, rule text in plain language, refs, plus rule facts)
or None. An alert always carries at least one source reference, so a rule with nothing to point at stays
silent. The loan officer decides.
"""

from datetime import date

from app.engine.evidence import statement_row_ref

STALE_DAYS = 14  # ponytail: fixed default, move to lender policy if officers need to tune it


def stale_records(transactions: list[dict], today: date, max_age_days: int = STALE_DAYS) -> dict | None:
    if not transactions:
        return None
    latest = max(transactions, key=lambda t: (t["date"], t["page"], t["row_index"]))
    age = (today - latest["date"]).days
    if age <= max_age_days:
        return None
    return {"type": "stale_records", "triggered_at": today.isoformat(),
            "rule": f"Records last updated {age} days ago. Stale records cannot support a current health assessment.",
            "refs": [statement_row_ref(latest)], "age_days": age}
