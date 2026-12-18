from datetime import datetime
from typing import Annotated, Literal
from uuid import uuid4

from fastapi import APIRouter, Depends
from pydantic import Field, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db, utc_now
from app.engine.passport import (
    EXPIRY,
    FIELDS,
    as_utc,
    hash_token,
    new_token,
    passport_figures,
    share_status,
)
from app.errors import ApiError
from app.models import Borrower, PassportShare, PassportView
from app.routers.assessment import load_declarations, load_transactions
from app.schemas import (
    CamelModel,
    PassportField,
    PassportShareCreated,
    PassportShareOut,
    PublicPassportOut,
    taka,
)

Db = Annotated[Session, Depends(get_db)]
Now = Annotated[datetime, Depends(utc_now)]

router = APIRouter(tags=["passport"])


class ShareIn(CamelModel):
    fields: Annotated[list[PassportField], Field(min_length=1)]
    expires_in: Literal["24h", "7d", "30d"]

    @field_validator("fields")
    @classmethod
    def _unique(cls, v):
        if len(set(v)) != len(v):
            raise ValueError("fields must not repeat")
        return [f for f in FIELDS if f in v]


class ViewIn(CamelModel):
    token: Annotated[str, Field(min_length=1, max_length=64)]


def _out(db: Session, s: PassportShare, now: datetime) -> dict:
    views = db.scalars(select(PassportView.at).where(PassportView.share_id == s.id)
                      .order_by(PassportView.id.desc())).all()
    # SQLite returns naive datetimes; every time leaves the API as UTC with its offset
    return {"id": s.id, "fields": s.fields, "created_at": as_utc(s.created_at), "expires_at": as_utc(s.expires_at),
            "revoked_at": s.revoked_at and as_utc(s.revoked_at), "status": share_status(s.expires_at, s.revoked_at, now),
            "views": len(views), "access_log": [{"at": as_utc(at)} for at in views]}


@router.post("/borrowers/{borrower_id}/passport/shares", response_model=PassportShareCreated, status_code=201)
def create_share(borrower_id: str, body: ShareIn, db: Db, now: Now):
    if db.get(Borrower, borrower_id) is None:
        raise ApiError(404, "BORROWER_NOT_FOUND", "Borrower not found.", {"id": borrower_id})
    token = new_token()
    s = PassportShare(id=uuid4().hex, borrower_id=borrower_id, token_hash=hash_token(token), fields=body.fields,
                      created_at=now, expires_at=now + EXPIRY[body.expires_in], revoked_at=None)
    db.add(s)
    db.commit()
    return _out(db, s, now) | {"token": token}


@router.get("/borrowers/{borrower_id}/passport/shares", response_model=list[PassportShareOut])
def list_shares(borrower_id: str, db: Db, now: Now):
    if db.get(Borrower, borrower_id) is None:
        raise ApiError(404, "BORROWER_NOT_FOUND", "Borrower not found.", {"id": borrower_id})
    shares = db.scalars(select(PassportShare).where(PassportShare.borrower_id == borrower_id)
                        .order_by(PassportShare.created_at.desc(), PassportShare.id)).all()
    return [_out(db, s, now) for s in shares]


@router.delete("/passport/shares/{share_id}", response_model=PassportShareOut)
def revoke_share(share_id: str, db: Db, now: Now):
    s = db.get(PassportShare, share_id)
    if s is None:
        raise ApiError(404, "SHARE_NOT_FOUND", "Passport share not found.", {"id": share_id})
    if s.revoked_at is None:  # revoking twice keeps the first time
        s.revoked_at = now
        db.commit()
    return _out(db, s, now)


@router.post("/p/view", response_model=PublicPassportOut)
def view_passport(body: ViewIn, db: Db, now: Now):
    """The public Passport. POST keeps the token out of URLs and access logs, and a view is recorded."""
    s = db.scalar(select(PassportShare).where(PassportShare.token_hash == hash_token(body.token)))
    if s is None:
        raise ApiError(404, "PASSPORT_NOT_FOUND", "This link is not valid.")
    status = share_status(s.expires_at, s.revoked_at, now)
    if status == "revoked":
        raise ApiError(410, "PASSPORT_REVOKED", "The borrower has withdrawn access.")
    if status == "expired":
        raise ApiError(410, "PASSPORT_EXPIRED", "This link has expired. Ask the borrower for a new one.")
    txs, withdrawn = load_transactions(db, s.borrower_id)
    if withdrawn:
        raise ApiError(403, "CONSENT_WITHDRAWN", "Statement consent was withdrawn.")
    b = db.get(Borrower, s.borrower_id)
    figures = passport_figures(txs, load_declarations(db, s.borrower_id), {"name": b.name, "area": b.area}, s.fields)
    for f in figures:
        if f.get("unit") == "BDT" and f["value"] is not None:
            f["value"] = taka(f["value"])
    db.add(PassportView(share_id=s.id, at=now))
    db.commit()
    return {"synthetic": b.synthetic, "shared_at": as_utc(s.created_at), "expires_at": as_utc(s.expires_at),
            "as_of": max((t["date"] for t in txs), default=None), "figures": figures}
