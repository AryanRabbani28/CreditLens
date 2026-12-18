from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.errors import ApiError
from app.models import Borrower, Consent, LedgerEntry, LedgerPhoto
from app.schemas import LedgerEntryOut, LedgerOut, LedgerPhotoOut, taka

Db = Annotated[Session, Depends(get_db)]

router = APIRouter(tags=["ledger"])


@router.get("/borrowers/{borrower_id}/ledger", response_model=LedgerOut, response_model_by_alias=True)
def get_ledger(borrower_id: str, db: Db):
    if db.get(Borrower, borrower_id) is None:
        raise ApiError(404, "BORROWER_NOT_FOUND", "Borrower not found.", {"id": borrower_id})
    photos = db.scalars(
        select(LedgerPhoto).where(LedgerPhoto.borrower_id == borrower_id).order_by(LedgerPhoto.taken_at)
    ).all()
    if not photos:
        return LedgerOut(photos=[], entries=[])
    # withdrawing ledger consent stops serving stored photos and entries; nothing is deleted
    consented = db.scalar(
        select(Consent.id).where(
            Consent.borrower_id == borrower_id, Consent.scope == "ledger", Consent.revoked_at.is_(None)
        ).limit(1)
    )
    if consented is None:
        raise ApiError(403, "CONSENT_WITHDRAWN", "Ledger consent was withdrawn.")
    entries = db.scalars(
        select(LedgerEntry).where(LedgerEntry.photo_id.in_([p.id for p in photos]))
        .order_by(LedgerEntry.date, LedgerEntry.photo_id, LedgerEntry.n)
    ).all()
    return LedgerOut(
        photos=[LedgerPhotoOut(id=p.id, width=p.width, height=p.height, taken_at=p.taken_at, synthetic=p.synthetic)
                for p in photos],
        entries=[LedgerEntryOut(id=e.id, photo_id=e.photo_id, n=e.n, date=e.date, amount=taka(e.amount_paisa),
                                type=e.type, note=e.note, marker={"x": e.marker_x, "y": e.marker_y},
                                provenance="declared")
                 for e in entries],
    )
