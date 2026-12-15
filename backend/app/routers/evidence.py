from datetime import UTC, datetime
from typing import Annotated, Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, Response
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.engine.categories import CATEGORIES
from app.engine.evidence import evidence_map
from app.errors import ApiError
from app.models import (
    Consent,
    Document,
    StatementPage,
    Transaction,
    TransactionCorrection,
)
from app.routers.assessment import load_declarations, load_transactions
from app.schemas import CamelModel, EvidenceMap, StatementPageOut, TransactionOut, taka

Db = Annotated[Session, Depends(get_db)]

router = APIRouter(tags=["evidence"])


class CorrectionIn(CamelModel):
    category: Literal[CATEGORIES]
    note: Annotated[str, Field(max_length=500)] | None = None


def _withdrawn() -> ApiError:
    return ApiError(403, "CONSENT_WITHDRAWN", "Statement consent was withdrawn.")


def _loaded(db: Session, borrower_id: str) -> list[dict]:
    txs, withdrawn = load_transactions(db, borrower_id)
    if withdrawn:
        raise _withdrawn()
    return txs


def _tx_out(t: dict) -> TransactionOut:
    return TransactionOut(
        id=t["id"], date=t["date"], description=t["description"], amount=taka(t["amount_paisa"]),
        direction=t["direction"], category=t["category"], category_confidence=t["category_confidence"],
        category_reason=t["category_reason"], provenance="observed",
        source={"kind": "statement_row", "documentId": t["document_id"], "page": t["page"],
                "rowIndex": t["row_index"], "bbox": list(t["bbox"])},
        flags=t["flags"], corrections=t["corrections"])


@router.get("/borrowers/{borrower_id}/transactions", response_model=list[TransactionOut], response_model_by_alias=True)
def list_transactions(borrower_id: str, db: Db):
    # ponytail: no pagination, ~300 rows per borrower; page when a borrower exceeds ~2,000
    return [_tx_out(t) for t in _loaded(db, borrower_id)]


@router.patch("/transactions/{tx_id}", response_model=TransactionOut, response_model_by_alias=True)
def recategorise(tx_id: str, body: CorrectionIn, db: Db):
    row = db.get(Transaction, tx_id)
    if row is None:
        raise ApiError(404, "TRANSACTION_NOT_FOUND", "Transaction not found.", {"id": tx_id})
    borrower_id = db.get(Document, row.document_id).borrower_id
    current = next(t for t in _loaded(db, borrower_id) if t["id"] == tx_id)
    if body.category != current["category"]:
        db.add(TransactionCorrection(
            id=uuid4().hex, transaction_id=tx_id, field="category", from_value=current["category"],
            to_value=body.category,
            by="officer",  # ponytail: no auth yet; record the signed-in officer once auth exists
            at=datetime.now(UTC), note=body.note))
        db.commit()
        current = next(t for t in _loaded(db, borrower_id) if t["id"] == tx_id)
    return _tx_out(current)


def _page(db: Session, doc_id: str, n: int) -> StatementPage:
    doc, page = db.get(Document, doc_id), db.get(StatementPage, (doc_id, n))
    if doc is None or page is None:
        raise ApiError(404, "PAGE_NOT_FOUND", "Statement page not found.", {"documentId": doc_id, "page": n})
    consented = db.scalar(
        select(Consent.id).where(
            Consent.borrower_id == doc.borrower_id, Consent.scope == "statements", Consent.revoked_at.is_(None)
        ).limit(1)
    )
    if consented is None:
        raise _withdrawn()
    return page


@router.get("/documents/{doc_id}/pages/{n}", response_model=StatementPageOut, response_model_by_alias=True)
def get_page(doc_id: str, n: int, db: Db):
    p = _page(db, doc_id, n)
    return StatementPageOut(document_id=doc_id, page=n, image_url=f"/documents/{doc_id}/pages/{n}/image",
                            width_pt=p.width_pt, height_pt=p.height_pt, pii_boxes=p.pii_boxes)


@router.get("/documents/{doc_id}/pages/{n}/image")
def get_page_image(doc_id: str, n: int, db: Db, masked: bool = True):
    p = _page(db, doc_id, n)
    png = p.png_masked if masked else p.png_raw  # never fall back from masked to raw
    if png is None:
        raise ApiError(404, "PAGE_IMAGE_NOT_FOUND", "Page image not found.", {"documentId": doc_id, "page": n})
    return Response(content=png, media_type="image/png", headers={"Cache-Control": "no-store"})


def _money(v: dict | None) -> dict | None:
    return v if v is None or v["unit"] != "BDT" else {**v, "value": taka(v["value"])}  # percent and weeks stay


@router.get("/borrowers/{borrower_id}/evidence-map", response_model=EvidenceMap, response_model_by_alias=True)
def get_evidence_map(borrower_id: str, db: Db):
    em = evidence_map(_loaded(db, borrower_id), load_declarations(db, borrower_id))
    flows = ("inflow", "outflow", "net")
    return EvidenceMap(
        date_from=em["date_from"], date_to=em["date_to"], weeks_of_records=em["weeks_of_records"],
        lean_threshold=None if em["lean_threshold"] is None else taka(em["lean_threshold"]),
        coverage=em["coverage"],
        weekly=[{**w, **{k: _money(w[k]) for k in flows}} for w in em["weekly"]],
        monthly=[{**m, **{k: _money(m[k]) for k in flows}} for m in em["monthly"]],
        summary={k: _money(v) for k, v in em["summary"].items()},
    )
