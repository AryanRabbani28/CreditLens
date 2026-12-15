from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.engine.affordability import INSUFFICIENT, affordability
from app.engine.evidence import (
    monthly_remittances,
    observed_instalments,
    weekly_mean,
    weekly_series,
)
from app.engine.forecast import MIN_HISTORY_WEEKS, MODEL_ID, MODEL_VERSION, forecast
from app.errors import ApiError
from app.models import Borrower, Consent, Document, Transaction, TransactionCorrection
from app.models import Declaration as DeclarationRow
from app.routers.policy import current_policy
from app.schemas import Affordability, ForecastResponse, taka

Db = Annotated[Session, Depends(get_db)]

HORIZONS = 12
WITHDRAWN = "Statement consent was withdrawn"

router = APIRouter(prefix="/borrowers", tags=["assessment"])


def load_transactions(db: Session, borrower_id: str) -> tuple[list[dict], bool]:
    """Returns (transactions, consent_withdrawn)."""
    if db.get(Borrower, borrower_id) is None:
        raise ApiError(404, "BORROWER_NOT_FOUND", "Borrower not found.", {"id": borrower_id})
    # withdrawing statement consent stops processing of stored statements; nothing is deleted
    has_documents = db.scalar(select(Document.id).where(Document.borrower_id == borrower_id).limit(1)) is not None
    consented = db.scalar(
        select(Consent.id).where(
            Consent.borrower_id == borrower_id, Consent.scope == "statements", Consent.revoked_at.is_(None)
        ).limit(1)
    )
    if has_documents and consented is None:
        return [], True
    rows = db.scalars(
        select(Transaction).join(Document, Transaction.document_id == Document.id)
        .where(Document.borrower_id == borrower_id)
        .order_by(Transaction.date, Transaction.document_id, Transaction.page, Transaction.row_index)
    ).all()
    corrections: dict[str, list[dict]] = {}
    for c in db.scalars(
        select(TransactionCorrection).join(Transaction, TransactionCorrection.transaction_id == Transaction.id)
        .join(Document, Transaction.document_id == Document.id).where(Document.borrower_id == borrower_id)
        .order_by(TransactionCorrection.at, TransactionCorrection.id)
    ):
        corrections.setdefault(c.transaction_id, []).append(
            {"from": c.from_value, "to": c.to_value, "by": c.by, "at": c.at, "note": c.note})
    return [
        {"id": t.id, "date": t.date, "amount_paisa": t.amount_paisa, "direction": t.direction,
         "category": corrections[t.id][-1]["to"] if t.id in corrections else t.category,
         "original_category": t.category, "category_confidence": t.category_confidence,
         "category_reason": t.category_reason, "flags": t.flags, "corrections": corrections.get(t.id, []),
         "description": t.description, "document_id": t.document_id, "page": t.page, "row_index": t.row_index,
         "bbox": (t.bbox_x0, t.bbox_top, t.bbox_x1, t.bbox_bottom)}
        for t in rows
    ], False


@router.get("/{borrower_id}/forecast", response_model=ForecastResponse, response_model_by_alias=True)
def get_forecast(borrower_id: str, db: Db):
    txs, withdrawn = load_transactions(db, borrower_id)
    series = weekly_series(txs)
    if len(series) < MIN_HISTORY_WEEKS:
        missing = [WITHDRAWN] if withdrawn else ["Fewer than 8 weeks of records"]
        raise ApiError(422, "INSUFFICIENT_EVIDENCE", INSUFFICIENT, {"missing": missing})
    return ForecastResponse(
        history_weeks=len(series),
        model={"id": MODEL_ID, "version": MODEL_VERSION},
        history=[{"week_start": ws, "value": taka(v), "provenance": "observed"} for ws, v in series],
        points=[
            {"week_start": p["week_start"], "horizon": p["horizon"], "p25": taka(p["p25"]), "p50": taka(p["p50"]),
             "p75": taka(p["p75"]), "baseline": taka(p["baseline_median"]),
             "baseline_seasonal": None if p["baseline_seasonal"] is None else taka(p["baseline_seasonal"]),
             "zone": p["zone"], "band": p["band"], "provenance": p["provenance"]}
            for p in forecast(series, HORIZONS)
        ],
    )


def load_declarations(db: Session, borrower_id: str) -> list[dict]:
    return [
        {"id": d.id, "kind": d.kind, "amount": d.amount_paisa, "frequency": d.frequency, "lender": d.lender,
         "remaining_instalments": d.remaining_instalments, "earner": d.earner, "source": d.source,
         "declared_by": d.declared_by, "declared_at": d.declared_at.isoformat()}
        for d in db.scalars(
            select(DeclarationRow).where(DeclarationRow.borrower_id == borrower_id)
            .order_by(DeclarationRow.declared_at, DeclarationRow.id)
        )
    ]


def _traced(v: dict) -> dict:
    return {**v, "value": taka(v["value"])}


@router.get("/{borrower_id}/affordability", response_model=Affordability, response_model_by_alias=True,
            response_model_exclude_none=True)
def get_affordability(borrower_id: str, db: Db):
    txs, withdrawn = load_transactions(db, borrower_id)
    series = weekly_series(txs)
    declarations = load_declarations(db, borrower_id)
    months, remit_refs = monthly_remittances(txs)
    out = affordability(
        history_weeks=len(series),
        forecast=forecast(series, HORIZONS) if len(series) >= MIN_HISTORY_WEEKS else [],
        declarations=declarations,
        observed_business_expense_weekly=weekly_mean(txs, "business_expense", "out"),
        observed_household_expense_weekly=weekly_mean(txs, "household_expense", "out"),
        observed_instalments=observed_instalments(txs, any(d["kind"] == "obligation" for d in declarations)),
        remittance_monthly_paisa=months,
        remittance_refs=remit_refs,
        policy=current_policy(db),
    )
    if out["status"] != "ok":
        if withdrawn:
            out["missing"] = [WITHDRAWN, *out["missing"]]
        return Affordability(**out)
    return Affordability(
        status="ok", policy_version=out["policy_version"],
        steps=[{**s, "value": _traced(s["value"])} for s in out["steps"]],
        recommended_max_instalment=_traced(out["recommended_max_instalment"]),
        instalment_lines=[
            {"lender": line["lender"], "weekly_amount": taka(line["weekly_paisa"]),
             "provenance": line["provenance"], "excluded": line["excluded"], "reason": line.get("reason")}
            for line in out["instalment_lines"]
        ],
    )
