import os
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import dhaka_today, get_db
from app.demo_data import add_new_week, reset
from app.engine.changes import what_changed
from app.engine.evidence import statement_row_ref
from app.errors import ApiError
from app.routers.alerts import capacity_refs, planned, pressure_alert
from app.routers.assessment import (
    HORIZONS,
    assess,
    first_instalment,
    load_transactions,
    weekly_capacity,
)
from app.schemas import DemoReset, WeekReplay, taka


def enabled() -> None:
    # Off unless the deployment opts in: /demo/reset wipes every table. ponytail: no auth anywhere yet, so the flag is
    # the only guard; the demo database holds synthetic data only.
    if os.environ.get("DEMO_CONTROLS") != "1":
        raise ApiError(404, "NOT_FOUND", "Not Found")


Db = Annotated[Session, Depends(get_db)]
Today = Annotated[date, Depends(dhaka_today)]
router = APIRouter(prefix="/demo", tags=["demo"], dependencies=[Depends(enabled)])


def _snapshot(db: Session, today: date) -> dict:
    txs, _ = load_transactions(db, "rina")
    out, series, _ = assess(db, "rina")
    ok = out["status"] == "ok"
    alert = pressure_alert(db, "rina", today, txs)
    return {
        "newest": max(t["date"] for t in txs),
        "recommended": out["recommended_max_instalment"]["value"] if ok else None,
        "capacity": weekly_capacity(out, series, HORIZONS).get(first_instalment(today)) if ok else None,
        "pressure": len(alert["weeks"]) if alert else 0 if planned(db, "rina") and ok else None,
        "refs": {"recommended": out["recommended_max_instalment"]["refs"] if ok else [],
                 "capacity": capacity_refs(series, txs) if ok else [],
                 "pressure": alert["refs"] if alert else []},
    }


@router.post("/replay-week", response_model=WeekReplay, response_model_by_alias=True)
def replay_week(db: Db, today: Today):
    """Adds Rina's prepared synthetic week (the live 'new week' moment) and says what it changed."""
    before = _snapshot(db, today) if load_transactions(db, "rina")[0] else None
    doc = add_new_week(db)  # DEMO_NOT_SEEDED when there is no statement, so `before` exists past this line
    new_rows = [statement_row_ref(t) for t in load_transactions(db, "rina")[0] if t["document_id"] == doc.document_id]
    lines = what_changed(before, _snapshot(db, today), first_instalment(today), new_rows)
    for line in lines:
        if line["unit"] == "BDT" and line["value"] is not None:
            line["value"] = taka(line["value"])
    return WeekReplay(document=doc, changes=lines)


@router.post("/reset", response_model=DemoReset)
def reset_demo(db: Db, today: Today):
    """Restores the seed: every decision, upload, correction and officer action is deleted."""
    return DemoReset(borrowers=reset(db, today))
