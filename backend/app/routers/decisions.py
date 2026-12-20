from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import Annotated, Literal
from uuid import uuid4

from fastapi import APIRouter, Depends
from pydantic import ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import dhaka_today, get_db
from app.engine.affordability import INSUFFICIENT
from app.errors import ApiError
from app.models import Borrower, Decision, PlannedInstalment
from app.routers.assessment import first_instalment, plan_schedule
from app.schemas import CamelModel, DecisionOut, paisa, taka

Db = Annotated[Session, Depends(get_db)]
Today = Annotated[date, Depends(dhaka_today)]

router = APIRouter(tags=["decisions"])

# FRONTEND.md §6.5; labels live in the frontend
REASON_CODES = ("EVIDENCE_INCOMPLETE", "FIELD_VISIT_FINDING", "POLICY_LIMIT", "BORROWER_REQUEST", "OTHER_OBLIGATIONS",
                "OTHER")
Taka = Annotated[Decimal, Field(decimal_places=2, max_digits=12)]


class LoanIn(CamelModel):
    model_config = ConfigDict(extra="forbid")
    principal: Annotated[Taka, Field(gt=0)]
    service_charge: Annotated[Taka, Field(ge=0)]
    tenor_weeks: Annotated[int, Field(ge=1)]


class FinalIn(CamelModel):
    model_config = ConfigDict(extra="forbid")
    amount: Annotated[Taka, Field(gt=0)]
    instalment: Annotated[Taka, Field(gt=0)]
    schedule: Literal["rigid", "fitted"]


class DecisionIn(CamelModel):
    # extra=forbid: the recommendation is computed here, never taken from the client
    model_config = ConfigDict(extra="forbid")
    loan: LoanIn
    outcome: Literal["approve", "modify", "decline"]
    final: FinalIn | None = None
    reason_code: Literal[REASON_CODES] | None = None
    reason_text: Annotated[str, Field(max_length=500)] | None = None
    officer: Annotated[str, Field(min_length=1, max_length=80)]


def _invalid(message: str) -> ApiError:
    return ApiError(422, "VALIDATION_ERROR", message, {})


def _terms(amount: int, instalment: int | None, schedule: str | None) -> dict | None:
    if instalment is None:
        return None
    return {"amount": taka(amount), "instalment": taka(instalment), "schedule": schedule}


def _above(principal: int, service_charge: int, tenor_weeks: int, rec: int | None) -> bool:
    """The equal weekly instalment (rounded up, like the rigid schedule's largest week) is above the recommendation."""
    return rec is not None and -(-(principal + service_charge) // tenor_weeks) > rec


def to_decision(d: Decision) -> DecisionOut:
    above = _above(d.principal_paisa, d.service_charge_paisa, d.tenor_weeks, d.rec_instalment_paisa)
    return DecisionOut(
        id=d.id, borrower_id=d.borrower_id, at=d.at, officer=d.officer, outcome=d.outcome,
        loan={"principal": taka(d.principal_paisa), "service_charge": taka(d.service_charge_paisa),
              "tenor_weeks": d.tenor_weeks},
        recommendation=_terms(d.principal_paisa, d.rec_instalment_paisa, d.rec_schedule),
        final=_terms(d.final_amount_paisa, d.final_instalment_paisa, d.final_schedule),
        reason_code=d.reason_code, reason_text=d.reason_text, is_override=d.outcome != "approve" or above,
        policy_version=d.policy_version,
    )


@router.post("/borrowers/{borrower_id}/decisions", response_model=DecisionOut, status_code=201,
             response_model_by_alias=True, response_model_exclude_none=True)
def create_decision(borrower_id: str, body: DecisionIn, db: Db, today: Today):
    if db.get(Borrower, borrower_id) is None:
        raise ApiError(404, "BORROWER_NOT_FOUND", "Borrower not found.", {"id": borrower_id})
    text = (body.reason_text or "").strip() or None
    if body.outcome != "approve" and (body.reason_code is None or text is None or len(text) < 10):
        raise _invalid("Modify and Decline need a reason code and a reason of at least 10 characters.")
    if (body.outcome == "modify") != (body.final is not None):
        raise _invalid("Final terms are given with Modify only.")

    loan = body.loan
    out, result, policy = plan_schedule(db, borrower_id, today, loan.principal, loan.service_charge, loan.tenor_weeks)
    if result is None and body.outcome == "approve":
        # nothing to approve: the officer can still modify or decline
        raise ApiError(422, "INSUFFICIENT_EVIDENCE", INSUFFICIENT, {"missing": out["missing"]})
    if (body.outcome == "approve" and result is not None
            and _above(paisa(loan.principal), paisa(loan.service_charge), loan.tenor_weeks,
                       out["recommended_max_instalment"]["value"])
            and (body.reason_code is None or text is None or len(text) < 10)):
        raise _invalid("Approving above the recommended maximum instalment needs a reason code and a reason of at "
                       "least 10 characters.")
    fitted = result and result["fitted"]
    moved = fitted and [w["instalment"] for w in fitted["weeks"]] != [w["instalment"] for w in result["rigid"]["weeks"]]

    d = Decision(
        id=uuid4().hex, borrower_id=borrower_id, at=datetime.now(UTC), officer=body.officer.strip(),
        outcome=body.outcome, principal_paisa=paisa(loan.principal), service_charge_paisa=paisa(loan.service_charge),
        tenor_weeks=loan.tenor_weeks,
        rec_instalment_paisa=out["recommended_max_instalment"]["value"] if result else None,
        rec_schedule=("fitted" if moved else "rigid") if result else None,
        final_amount_paisa=paisa(body.final.amount) if body.final else None,
        final_instalment_paisa=paisa(body.final.instalment) if body.final else None,
        final_schedule=body.final.schedule if body.final else None,
        reason_code=body.reason_code, reason_text=text, policy_version=policy.version,
    )
    db.add(d)
    db.flush()
    if body.outcome == "approve":
        agreed = (fitted if moved else result["rigid"])["weeks"]
        planned = [(date.fromisoformat(w["week_start"]), w["instalment"]) for w in agreed]
    elif body.outcome == "modify":
        # ponytail: the officer's instalment every week; a modified fitted schedule is not stored week by week
        start = first_instalment(today)
        planned = [(start + timedelta(weeks=i), d.final_instalment_paisa) for i in range(loan.tenor_weeks)]
    else:
        planned = []
    db.add_all(PlannedInstalment(decision_id=d.id, week_start=w, instalment_paisa=v) for w, v in planned)
    db.commit()
    return to_decision(d)


@router.get("/decisions/overrides", response_model=list[DecisionOut], response_model_by_alias=True,
            response_model_exclude_none=True)
def override_log(db: Db):
    """Every decision, newest first; isOverride marks the ones that differ from the recommendation."""
    return [to_decision(d) for d in db.scalars(select(Decision).order_by(Decision.at.desc(), Decision.id.desc()))]
