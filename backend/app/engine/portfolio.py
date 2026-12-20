"""Portfolio summary rules: plain data in, plain data out. Status, lean weeks and the next instalment of one borrower."""

from datetime import date, timedelta

WINDOW = 4  # forecast weeks 1–4 are the actionable horizon


def portfolio_status(has_records: bool, assessment_ok: bool, alerts: list[dict], lean_next4: int,
                     zero_capacity: bool = False) -> str:
    """First match wins. An estimate of zero capacity is never "healthy"."""
    if any(a["type"] == "stale_records" for a in alerts):
        return "stale"
    if alerts:
        return "alert"
    if not has_records:
        return "new"
    if not assessment_ok:
        return "insufficient_evidence"
    return "watch" if lean_next4 > 0 or zero_capacity else "healthy"


def lean_weeks_next4(forecast_points: list[dict], lean_threshold: int | None) -> int:
    """Forecast weeks among the first 4 whose P25 business income is below the lean threshold (paisa)."""
    if lean_threshold is None:
        return 0
    return sum(p["p25"] < lean_threshold for p in forecast_points[:WINDOW])


def next_instalment(planned: list[dict], loan_rows: list[dict], today: date) -> dict | None:
    """{date, amount_paisa}: the earliest planned week not yet over, else the newest observed lender payment projected."""
    upcoming = [p for p in planned if p["week_start"] >= today]
    if upcoming:
        first = min(upcoming, key=lambda p: p["week_start"])
        return {"date": first["week_start"], "amount_paisa": first["instalment"]}
    if not loan_rows:
        return None
    last = max(loan_rows, key=lambda t: t["date"])
    # ponytail: weekly cadence assumed for observed lender payments; read the cadence from the rows if lenders differ
    weeks = max(1, -(-(today - last["date"]).days // 7))
    return {"date": last["date"] + timedelta(weeks=weeks), "amount_paisa": last["amount_paisa"]}
