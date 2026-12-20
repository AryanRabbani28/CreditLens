from datetime import UTC, date, datetime
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import DHAKA, dhaka_today, get_db
from app.engine.evidence import lean_threshold
from app.engine.forecast import MIN_HISTORY_WEEKS, forecast
from app.engine.portfolio import lean_weeks_next4, next_instalment, portfolio_status
from app.errors import ApiError
from app.models import Borrower
from app.routers.alerts import compute_alerts, planned
from app.routers.assessment import (
    HORIZONS,
    assess,
    load_declarations,
    load_transactions,
)
from app.schemas import BorrowerSummary, NextInstalment

Db = Annotated[Session, Depends(get_db)]
Today = Annotated[date, Depends(dhaka_today)]

router = APIRouter(prefix="/borrowers", tags=["borrowers"])


def newest_record(txs: list[dict], declarations: list[dict]) -> date | None:
    """The later of the newest statement row and the newest declaration (its Dhaka date)."""
    days = [t["date"] for t in txs[-1:]]  # load_transactions sorts by date
    for d in declarations:
        at = datetime.fromisoformat(d["declared_at"])  # SQLite hands back naive UTC
        days.append(at.replace(tzinfo=at.tzinfo or UTC).astimezone(DHAKA).date())
    return max(days, default=None)


def to_summary(db: Session, b: Borrower, today: date) -> BorrowerSummary:
    """Status, alerts, lean weeks, next instalment and last update come from the evidence on every request."""
    txs, withdrawn = load_transactions(db, b.id)
    declarations = load_declarations(db, b.id)
    out, series, _ = assess(db, b.id)
    alerts = [] if withdrawn else compute_alerts(db, b.id, today)
    points = forecast(series, HORIZONS) if len(series) >= MIN_HISTORY_WEEKS else []
    lean = lean_weeks_next4(points, lean_threshold([v for _, v in series]))
    loan_rows = [t for t in txs if t["category"] == "loan_repayment" and t["direction"] == "out"]
    nxt = next_instalment(planned(db, b.id), loan_rows, today)
    newest = min(newest_record(txs, declarations) or b.last_updated, today)
    ok = out["status"] == "ok"
    zero = ok and out["recommended_max_instalment"]["value"] == 0
    return BorrowerSummary(
        id=b.id, name=b.name, occupation=b.occupation, area=b.area,
        status=portfolio_status(bool(txs or declarations or withdrawn), ok, alerts, lean, zero),
        last_updated=newest, days_since_update=(today - newest).days, open_alerts=len(alerts),
        next_instalment=nxt and NextInstalment(date=nxt["date"], amount=round(nxt["amount_paisa"] / 100)),
        lean_weeks_next4=lean, synthetic=b.synthetic,
    )


# ponytail: no pagination; one officer's portfolio is tens of rows. Add page/pageSize when a full branch is loaded.
@router.get("", response_model=list[BorrowerSummary], response_model_exclude_none=True)
def list_borrowers(db: Db, today: Today):
    rows = db.scalars(select(Borrower).order_by(Borrower.id))
    return [to_summary(db, b, today) for b in rows]


@router.get("/{borrower_id}", response_model=BorrowerSummary, response_model_exclude_none=True)
def get_borrower(borrower_id: str, db: Db, today: Today):
    b = db.get(Borrower, borrower_id)
    if b is None:
        raise ApiError(404, "BORROWER_NOT_FOUND", "Borrower not found.", {"id": borrower_id})
    return to_summary(db, b, today)
