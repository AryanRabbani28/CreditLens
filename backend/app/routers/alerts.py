from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import dhaka_today, get_db
from app.engine.alerts import pressure_weeks, stale_records
from app.engine.evidence import statement_row_ref
from app.engine.forecast import MODEL_ID, MODEL_VERSION
from app.errors import ApiError
from app.models import Decision, PlannedInstalment
from app.routers.assessment import HORIZONS, assess, load_transactions, weekly_capacity
from app.schemas import AlertOut, taka

Db = Annotated[Session, Depends(get_db)]
Today = Annotated[date, Depends(dhaka_today)]

router = APIRouter(tags=["alerts"])


def planned(db: Session, borrower_id: str) -> list[dict]:
    """The schedule agreed in the latest decision; empty when declined, undecided or decided before schedules were
    stored."""
    latest = db.scalars(select(Decision).where(Decision.borrower_id == borrower_id)
                        .order_by(Decision.at.desc(), Decision.id.desc()).limit(1)).first()
    if latest is None:
        return []
    return [{"week_start": p.week_start, "instalment": p.instalment_paisa} for p in db.scalars(
        select(PlannedInstalment).where(PlannedInstalment.decision_id == latest.id))]


def capacity_refs(series: list, txs: list[dict]) -> list[dict]:
    """The forecast model plus the income rows of the last 4 complete weeks, the most direct evidence behind it."""
    recent = series[-4][0]
    rows = [statement_row_ref(t) for t in txs
            if t["category"] == "business_income" and t["direction"] == "in" and t["date"] >= recent]
    model = {"kind": "model", "modelId": MODEL_ID, "version": MODEL_VERSION, "quantile": "p25", "inputs": [],
             "assumptions": ["Weekly P25 business income minus expenses, existing instalments and the safety buffer",
                             "Instalments as agreed in the latest decision"]}
    return [model, *rows]


def pressure_alert(db: Session, borrower_id: str, today: date, txs: list[dict]) -> dict | None:
    plan = planned(db, borrower_id)
    if not plan:
        return None
    out, series, _ = assess(db, borrower_id)
    if out["status"] != "ok":
        return None
    return pressure_weeks(plan, weekly_capacity(out, series, HORIZONS), today, capacity_refs(series, txs))


def compute_alerts(db: Session, borrower_id: str, today: date) -> list[dict]:
    txs, withdrawn = load_transactions(db, borrower_id)
    if withdrawn:
        raise ApiError(403, "CONSENT_WITHDRAWN", "Statement consent was withdrawn.")
    return [a for a in (pressure_alert(db, borrower_id, today, txs), stale_records(txs, today)) if a]


@router.get("/borrowers/{borrower_id}/alerts", response_model=list[AlertOut], response_model_by_alias=True,
            response_model_exclude_none=True)
def get_alerts(borrower_id: str, db: Db, today: Today):
    found = compute_alerts(db, borrower_id, today)
    return [AlertOut(id=f"{a['type']}:{a['triggered_at']}", **{k: v for k, v in a.items() if k not in ("weeks", "age_days")},
                     weeks=[{"week_start": w["week_start"], "instalment": taka(w["instalment"]),
                             "capacity_p25": taka(w["capacity_p25"])} for w in a.get("weeks", [])] or None)
            for a in found]
