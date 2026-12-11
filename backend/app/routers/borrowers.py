from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import dhaka_today, get_db
from app.errors import ApiError
from app.models import Borrower
from app.schemas import BorrowerSummary, NextInstalment

Db = Annotated[Session, Depends(get_db)]
Today = Annotated[date, Depends(dhaka_today)]

router = APIRouter(prefix="/borrowers", tags=["borrowers"])


def to_summary(b: Borrower, today: date) -> BorrowerSummary:
    nxt = None
    if b.next_instalment_date and b.next_instalment_amount is not None:
        nxt = NextInstalment(date=b.next_instalment_date, amount=b.next_instalment_amount)
    return BorrowerSummary(
        id=b.id, name=b.name, occupation=b.occupation, area=b.area, status=b.status,
        last_updated=b.last_updated, days_since_update=(today - b.last_updated).days,
        open_alerts=b.open_alerts, next_instalment=nxt,
        lean_weeks_next4=b.lean_weeks_next4, synthetic=b.synthetic,
    )


# ponytail: no pagination; one officer's portfolio is tens of rows. Add page/pageSize when a full branch is loaded.
@router.get("", response_model=list[BorrowerSummary], response_model_exclude_none=True)
def list_borrowers(db: Db, today: Today):
    rows = db.scalars(select(Borrower).order_by(Borrower.id))
    return [to_summary(b, today) for b in rows]


@router.get("/{borrower_id}", response_model=BorrowerSummary, response_model_exclude_none=True)
def get_borrower(borrower_id: str, db: Db, today: Today):
    b = db.get(Borrower, borrower_id)
    if b is None:
        raise ApiError(404, "BORROWER_NOT_FOUND", "Borrower not found.", {"id": borrower_id})
    return to_summary(b, today)
