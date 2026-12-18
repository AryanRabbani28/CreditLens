from datetime import UTC, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.engine.reconcile import candidates, ledger_ref, summary
from app.errors import ApiError
from app.models import LedgerEntry, LedgerPhoto, ReconciliationAction
from app.routers.assessment import load_transactions
from app.routers.ledger import load_ledger
from app.schemas import CamelModel, Reconciliation, TracedValue, taka

Db = Annotated[Session, Depends(get_db)]

router = APIRouter(tags=["reconciliation"])

STATUS = {"confirm": "confirmed", "reject": "rejected", "undo": "pending"}


class ActionIn(CamelModel):
    action: Literal["confirm", "reject", "undo"]


def _state(db: Session, borrower_id: str):
    """(entries, transactions, candidates, latest action per match id), or None when there is no ledger."""
    _, entries = load_ledger(db, borrower_id)
    if not entries:
        return None
    txs, withdrawn = load_transactions(db, borrower_id)
    if withdrawn:
        raise ApiError(403, "CONSENT_WITHDRAWN", "Statement consent was withdrawn.")
    latest = {a.match_id: a for a in db.scalars(
        select(ReconciliationAction).where(ReconciliationAction.borrower_id == borrower_id)
        .order_by(ReconciliationAction.id))}
    return entries, txs, candidates(entries, txs), latest


def _status(latest: dict, match_id: str) -> str:
    a = latest.get(match_id)
    return STATUS[a.action] if a else "pending"


def _out(state) -> dict:
    if state is None:
        return {"candidates": [], "summary": None}
    entries, txs, cands, latest = state
    by_tx, by_entry = {t["id"]: t for t in txs}, {e["id"]: e for e in entries}
    confirmed = [c for c in cands if _status(latest, c["id"]) == "confirmed"]
    s = summary(entries, txs, confirmed)

    def tv(paisa: int, provenance: str, refs: list[dict]) -> TracedValue:
        return TracedValue(value=taka(paisa), unit="BDT", provenance=provenance, refs=refs)

    out = []
    for c in cands:
        t, e, a = by_tx[c["transaction_id"]], by_entry[c["ledger_entry_id"]], latest.get(c["id"])
        decided = a is not None and a.action != "undo"
        out.append({
            "id": c["id"], "score": c["score"], "days_apart": c["days_apart"], "reasons": c["reasons"],
            "digital": {"id": t["id"], "date": t["date"], "amount": taka(t["amount_paisa"]),
                        "direction": t["direction"], "description": t["description"], "provenance": "observed",
                        "source": c["refs"][0]},
            "ledger": {"id": e["id"], "n": e["n"], "date": e["date"], "amount": taka(e["amount_paisa"]),
                       "type": e["type"], "note": e["note"], "provenance": "declared", "source": ledger_ref(e)},
            "status": _status(latest, c["id"]),
            "decided_by": a.by if decided else None, "decided_at": a.at if decided else None,
        })
    return {"candidates": out, "summary": {
        "date_from": s["date_from"], "date_to": s["date_to"],
        "digital_income": tv(s["digital_income"], "observed", s["digital_refs"]),
        "ledger_income": tv(s["ledger_income"], "declared", s["ledger_refs"]),
        # an officer decision over observed and declared sources, so neither of those
        "confirmed_duplicates": tv(s["confirmed_duplicates"], "inferred", s["duplicate_refs"]),
        "reconciled_income": tv(s["reconciled_income"], "inferred", s["digital_refs"] + s["ledger_refs"]),
    }}


@router.get("/borrowers/{borrower_id}/reconciliation", response_model=Reconciliation, response_model_by_alias=True)
def get_reconciliation(borrower_id: str, db: Db):
    return _out(_state(db, borrower_id))


@router.post("/reconciliation/{match_id}", response_model=Reconciliation, response_model_by_alias=True)
def decide(match_id: str, body: ActionIn, db: Db):
    not_found = ApiError(404, "MATCH_NOT_FOUND", "Candidate match not found.", {"id": match_id})
    entry = db.get(LedgerEntry, match_id.split(":", 1)[0])
    if entry is None:
        raise not_found
    borrower_id = db.get(LedgerPhoto, entry.photo_id).borrower_id
    state = _state(db, borrower_id)
    _, _, cands, latest = state
    match = next((c for c in cands if c["id"] == match_id), None)
    if match is None:
        raise not_found
    if body.action == "confirm":
        # one bKash row is one payment, one ledger line is one payment: each can be the duplicate of only one other
        clash = next((c for c in cands if c["id"] != match_id and _status(latest, c["id"]) == "confirmed"
                      and (c["transaction_id"] == match["transaction_id"]
                           or c["ledger_entry_id"] == match["ledger_entry_id"])), None)
        if clash:
            raise ApiError(409, "ALREADY_MATCHED", "One side of this match is already confirmed in another match.",
                           {"matchId": clash["id"]})
    db.add(ReconciliationAction(
        borrower_id=borrower_id, match_id=match_id, ledger_entry_id=match["ledger_entry_id"],
        transaction_id=match["transaction_id"], action=body.action,
        by="officer",  # ponytail: no auth yet; record the signed-in officer once auth exists
        at=datetime.now(UTC)))
    db.commit()
    return _out(_state(db, borrower_id))
