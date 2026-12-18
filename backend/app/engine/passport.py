"""Financial Passport: share tokens, share status and the figures a borrower can share. Plain data in and out.

A share token is a bearer secret: 128 random bits, shown to the borrower once, stored only as its SHA-256.
The figures are summary numbers with provenance and no source rows, so a lender sees no statement rows,
phone numbers or account numbers.
"""

import hashlib
import secrets
from datetime import UTC, datetime, timedelta

from app.engine.affordability import weekly_amount
from app.engine.evidence import evidence_map, observed_instalments

FIELDS = ("income", "lean", "obligations", "history", "identity")  # display order
EXPIRY = {"24h": timedelta(hours=24), "7d": timedelta(days=7), "30d": timedelta(days=30)}


def new_token() -> str:
    return secrets.token_urlsafe(16)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def as_utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)  # SQLite returns naive datetimes; we store UTC


def share_status(expires_at: datetime, revoked_at: datetime | None, now: datetime) -> str:
    if revoked_at is not None:
        return "revoked"
    return "expired" if now >= as_utc(expires_at) else "active"


def passport_figures(txs: list[dict], declarations: list[dict], borrower: dict, fields: list[str]) -> list[dict]:
    """The chosen figures in FIELDS order. Amounts are weekly paisa; `of` is the number of weeks of records."""
    ev = evidence_map(txs, declarations)
    n = ev["weeks_of_records"]
    s = ev["summary"]

    def figure(key, unit, provenance, value, of=n):
        return {"id": key, "value": value, "unit": unit, "of": of, "provenance": provenance}

    out = []
    for key in (f for f in FIELDS if f in fields):
        if key == "income":
            out.append(figure(key, "BDT", "observed", s["avg_weekly_income"] and s["avg_weekly_income"]["value"]))
        elif key == "lean":
            out.append(figure(key, "weeks", "inferred", s["lean_weeks"] and s["lean_weeks"]["value"]))
        elif key == "obligations":
            declared = [d for d in declarations if d["kind"] == "obligation"]
            observed = observed_instalments(txs, bool(declared))
            if declared:
                out.append(figure(key, "BDT", "declared", sum(weekly_amount(d) for d in declared), None))
            elif observed:
                out.append(figure(key, "BDT", "observed", observed[0]["weekly_paisa"], None))
            else:
                out.append(figure(key, "BDT", "inferred", 0, None))  # none recorded
        elif key == "history":
            weeks = {w["week_start"] for w in ev["weekly"]}
            paid = {t["date"] - timedelta(days=t["date"].weekday()) for t in txs
                    if t["category"] == "loan_repayment" and t["direction"] == "out"}
            out.append(figure(key, "weeks", "observed", len(weeks & paid) if weeks else None))
        else:  # identity: recorded by the officer at intake
            out.append({"id": key, "name": borrower["name"], "area": borrower["area"], "provenance": "declared"})
    return out
