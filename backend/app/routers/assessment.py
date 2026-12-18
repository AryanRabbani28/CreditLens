from datetime import date, timedelta
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import dhaka_today, get_db
from app.engine.affordability import INSUFFICIENT, affordability
from app.engine.evidence import (
    monthly_remittances,
    observed_instalments,
    weekly_mean,
    weekly_series,
)
from app.engine.forecast import MIN_HISTORY_WEEKS, MODEL_ID, MODEL_VERSION, forecast
from app.engine.schedule import fit_schedule
from app.errors import ApiError
from app.models import Borrower, Consent, Document, Transaction, TransactionCorrection
from app.models import Declaration as DeclarationRow
from app.routers.policy import current_policy, current_settings
from app.schemas import (
    Affordability,
    ForecastResponse,
    PolicySettings,
    ScheduleResult,
    paisa,
    taka,
)

Db = Annotated[Session, Depends(get_db)]
Today = Annotated[date, Depends(dhaka_today)]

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


def assess(db: Session, borrower_id: str) -> tuple[dict, list, bool]:
    """Affordability engine output (paisa) plus the weekly income series and whether consent was withdrawn."""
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
    if out["status"] != "ok" and withdrawn:
        out["missing"] = [WITHDRAWN, *out["missing"]]
    return out, series, withdrawn


@router.get("/{borrower_id}/affordability", response_model=Affordability, response_model_by_alias=True,
            response_model_exclude_none=True)
def get_affordability(borrower_id: str, db: Db):
    out, _, _ = assess(db, borrower_id)
    if out["status"] != "ok":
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


Taka = Annotated[Decimal, Query(decimal_places=2, max_digits=12)]
NO_SCHEDULE = "No schedule within lender limits avoids pressure weeks. Consider reviewing loan size or tenor."


def _option(o: dict) -> dict:
    t = o["totals"]
    return {"kind": o["kind"], "pressure_weeks": o["pressure_weeks"],
            "totals": {"principal": taka(t["principal"]), "service_charge": taka(t["service_charge"]),
                       "total_repayment": taka(t["total_repayment"]), "maturity": t["maturity"]},
            "weeks": [{"week_start": w["week_start"], "instalment": taka(w["instalment"]),
                       "capacity_p25": taka(w["capacity_p25"]), "pressure": w["pressure"]} for w in o["weeks"]]}


def first_instalment(today: date) -> date:
    return today + timedelta(days=7 - today.weekday())  # the Monday after today


def weekly_capacity(out: dict, series: list, horizons: int) -> dict[date, int]:
    """{week_start: paisa} repayment capacity at P25: that week's P25 business income minus the affordability
    deductions (expenses, existing instalments, buffer). `out` must be an ok affordability result."""
    steps = {s["key"]: s["value"]["value"] for s in out["steps"]}
    deductions = steps["income"] - steps["remaining"]
    # ponytail: the same weekly deductions every week; only the P25 income varies week to week
    return {p["week_start"]: p["p25"] - deductions for p in forecast(series, horizons)}


def plan_schedule(db: Session, borrower_id: str, today: date, principal: Decimal, service_charge: Decimal,
                  tenor_weeks: int) -> tuple[dict, dict | None, PolicySettings]:
    """(affordability output, fit_schedule result or None when evidence is insufficient, policy). Paisa inside."""
    policy = current_settings(db)
    if not policy.tenor_min_weeks <= tenor_weeks <= policy.tenor_max_weeks:
        raise ApiError(422, "VALIDATION_ERROR",
                       f"Tenor must be {policy.tenor_min_weeks}–{policy.tenor_max_weeks} weeks under lender policy.",
                       {"tenorWeeks": tenor_weeks})
    out, series, _ = assess(db, borrower_id)
    if out["status"] != "ok":
        return out, None, policy

    start = first_instalment(today)
    first = (start - series[-1][0]).days // 7  # forecast horizon of the first instalment week
    cap = weekly_capacity(out, series, first + tenor_weeks - 1)
    result = fit_schedule(
        principal=paisa(principal), service_charge=paisa(service_charge), tenor_weeks=tenor_weeks,
        start_week=start.isoformat(), capacity_p25=[cap[start + timedelta(weeks=i)] for i in range(tenor_weeks)],
        min_instalment=paisa(policy.min_instalment), max_shift=paisa(policy.max_weekly_shift),
        max_instalment=paisa(policy.max_instalment),
    )
    return out, result, policy


@router.get("/{borrower_id}/schedule", response_model=ScheduleResult, response_model_by_alias=True,
            response_model_exclude_none=True)
def get_schedule(
    borrower_id: str, db: Db, today: Today,
    principal: Annotated[Taka, Query(gt=0)],
    service_charge: Annotated[Taka, Query(alias="serviceCharge", ge=0)],
    tenor_weeks: Annotated[int, Query(alias="tenorWeeks", ge=1)],
):
    out, result, policy = plan_schedule(db, borrower_id, today, principal, service_charge, tenor_weeks)
    if result is None:
        raise ApiError(422, "INSUFFICIENT_EVIDENCE", INSUFFICIENT, {"missing": out["missing"]})
    return ScheduleResult(
        feasible=result["feasible"], rigid=_option(result["rigid"]),
        fitted=_option(result["fitted"]) if result["fitted"] else None,
        constraints=result["constraints"], message=None if result["feasible"] else NO_SCHEDULE,
        policy_version=policy.version,
    )
