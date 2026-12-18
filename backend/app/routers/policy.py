from datetime import UTC, datetime
from decimal import Decimal
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends
from pydantic import Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.engine.affordability import Policy
from app.errors import ApiError
from app.models import PolicyVersion
from app.schemas import CamelModel, PolicySettings, paisa, taka

Db = Annotated[Session, Depends(get_db)]

router = APIRouter(prefix="/policy", tags=["policy"])

Taka = Annotated[Decimal, Field(ge=0, decimal_places=2, max_digits=12)]
Pct = Annotated[float, Field(ge=0, le=1)]
Weeks = Annotated[int, Field(ge=1)]

# G: confirm with officers
DEFAULTS = PolicySettings(
    version="default-1", created_at=None, buffer_pct=0.125, cap_pct=0.15, cap_abs=None, min_instalment=100,
    max_instalment=5000, max_weekly_shift=500, tenor_min_weeks=12, tenor_max_weeks=52,
)


class PolicyIn(CamelModel):
    buffer_pct: Pct
    cap_pct: Pct
    cap_abs: Taka | None
    min_instalment: Taka
    max_instalment: Taka
    max_weekly_shift: Taka
    tenor_min_weeks: Weeks
    tenor_max_weeks: Weeks


def _latest(db: Session) -> PolicyVersion | None:
    # "v10" sorts before "v9" as text, so order by length first
    return db.scalar(
        select(PolicyVersion).order_by(func.length(PolicyVersion.version).desc(), PolicyVersion.version.desc()).limit(1)
    )


def current_policy(db: Session) -> Policy:
    p = _latest(db)
    return Policy() if p is None else Policy(p.version, p.buffer_pct, p.cap_pct, p.cap_abs_paisa)


def _settings(p: PolicyVersion) -> PolicySettings:
    return PolicySettings(
        version=p.version, created_at=p.created_at, buffer_pct=p.buffer_pct, cap_pct=p.cap_pct,
        cap_abs=None if p.cap_abs_paisa is None else taka(p.cap_abs_paisa),
        min_instalment=taka(p.min_instalment_paisa), max_instalment=taka(p.max_instalment_paisa),
        max_weekly_shift=taka(p.max_weekly_shift_paisa), tenor_min_weeks=p.tenor_min_weeks,
        tenor_max_weeks=p.tenor_max_weeks,
    )


def current_settings(db: Session) -> PolicySettings:
    p = _latest(db)
    return DEFAULTS if p is None else _settings(p)


@router.get("", response_model=PolicySettings, response_model_by_alias=True)
def get_policy(db: Db):
    return current_settings(db)


# ponytail: no auth on PUT /policy yet, like every officer endpoint today; add officer auth before this leaves the demo.
@router.put("", response_model=PolicySettings, response_model_by_alias=True)
def put_policy(body: PolicyIn, db: Db):
    """Appends a version. Applies to new assessments from now; existing assessments keep the policy they were made under."""
    if body.min_instalment > body.max_instalment:
        raise ApiError(422, "VALIDATION_ERROR", "minInstalment cannot be larger than maxInstalment.", {})
    if body.tenor_min_weeks > body.tenor_max_weeks:
        raise ApiError(422, "VALIDATION_ERROR", "tenorMinWeeks cannot be larger than tenorMaxWeeks.", {})
    n = db.scalar(select(func.count()).select_from(PolicyVersion))
    p = PolicyVersion(
        id=uuid4().hex, version=f"v{n + 1}", created_at=datetime.now(UTC), buffer_pct=body.buffer_pct,
        cap_pct=body.cap_pct, cap_abs_paisa=None if body.cap_abs is None else paisa(body.cap_abs),
        min_instalment_paisa=paisa(body.min_instalment), max_instalment_paisa=paisa(body.max_instalment),
        max_weekly_shift_paisa=paisa(body.max_weekly_shift), tenor_min_weeks=body.tenor_min_weeks,
        tenor_max_weeks=body.tenor_max_weeks,
    )
    db.add(p)
    db.commit()
    return _settings(p)
