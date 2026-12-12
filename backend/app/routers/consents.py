from datetime import UTC, datetime
from typing import Annotated, Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.errors import ApiError
from app.models import Borrower, Consent
from app.schemas import CamelModel, ConsentRecord

Db = Annotated[Session, Depends(get_db)]

router = APIRouter(prefix="/borrowers", tags=["consents"])


class ConsentIn(CamelModel):
    scope: Literal["statements", "ledger", "passport"]
    given_by: Literal["borrower", "officer"]


@router.post("/{borrower_id}/consent", response_model=ConsentRecord, status_code=201, response_model_by_alias=True)
def give_consent(borrower_id: str, body: ConsentIn, db: Db):
    if db.get(Borrower, borrower_id) is None:
        raise ApiError(404, "BORROWER_NOT_FOUND", "Borrower not found.", {"id": borrower_id})
    c = Consent(id=uuid4().hex, borrower_id=borrower_id, scope=body.scope, given_by=body.given_by, given_at=datetime.now(UTC))
    db.add(c)
    db.commit()
    return ConsentRecord(id=c.id, scope=c.scope, given_by=c.given_by, given_at=c.given_at)


@router.delete("/{borrower_id}/consent/{scope}", status_code=204)
def revoke_consent(borrower_id: str, scope: Literal["statements", "ledger", "passport"], db: Db):
    if db.get(Borrower, borrower_id) is None:
        raise ApiError(404, "BORROWER_NOT_FOUND", "Borrower not found.", {"id": borrower_id})
    active = db.scalars(
        select(Consent).where(Consent.borrower_id == borrower_id, Consent.scope == scope, Consent.revoked_at.is_(None))
    ).all()
    if not active:
        raise ApiError(404, "CONSENT_NOT_FOUND", "No active consent of that scope.", {"scope": scope})
    now = datetime.now(UTC)
    for c in active:
        c.revoked_at = now
    db.commit()
    return Response(status_code=204)
