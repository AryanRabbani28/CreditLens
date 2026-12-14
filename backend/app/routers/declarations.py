from datetime import UTC, datetime
from decimal import Decimal
from typing import Annotated, Literal
from uuid import uuid4

from fastapi import APIRouter, Depends
from pydantic import ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.errors import ApiError
from app.models import Borrower
from app.models import Declaration as DeclarationRow
from app.schemas import CamelModel, Declaration, paisa, taka

Db = Annotated[Session, Depends(get_db)]

router = APIRouter(prefix="/borrowers", tags=["declarations"])


class DeclarationIn(CamelModel):
    # extra=forbid: earner is a role; a stray free-text name field is rejected, not silently dropped.
    model_config = ConfigDict(extra="forbid")

    kind: Literal["household_expense", "business_expense", "obligation", "other_income"]
    amount: Annotated[Decimal, Field(gt=0, decimal_places=2, max_digits=12)]  # taka
    frequency: Literal["weekly", "monthly"]
    lender: Annotated[str, Field(min_length=1, max_length=100)] | None = None
    remaining_instalments: Annotated[int, Field(ge=0)] | None = None
    earner: Literal["spouse", "child", "parent", "other"] | None = None
    source: Literal["wage", "remittance", "allowance", "other"] | None = None
    declared_by: Literal["borrower", "officer"]


def to_declaration(d: DeclarationRow) -> Declaration:
    return Declaration(
        id=d.id, borrower_id=d.borrower_id, kind=d.kind, amount=taka(d.amount_paisa), frequency=d.frequency,
        lender=d.lender, remaining_instalments=d.remaining_instalments, earner=d.earner, source=d.source,
        declared_by=d.declared_by, declared_at=d.declared_at,
    )


def _require_borrower(db: Session, borrower_id: str) -> None:
    if db.get(Borrower, borrower_id) is None:
        raise ApiError(404, "BORROWER_NOT_FOUND", "Borrower not found.", {"id": borrower_id})


def _invalid(message: str) -> ApiError:
    return ApiError(422, "VALIDATION_ERROR", message, {})


@router.post("/{borrower_id}/declarations", response_model=Declaration, status_code=201,
             response_model_by_alias=True, response_model_exclude_none=True)
def create_declaration(borrower_id: str, body: DeclarationIn, db: Db):
    _require_borrower(db, borrower_id)
    if body.kind != "obligation" and (body.lender is not None or body.remaining_instalments is not None):
        raise _invalid("lender and remainingInstalments apply to obligations only.")
    if body.kind != "other_income" and (body.earner is not None or body.source is not None):
        raise _invalid("earner and source apply to other income only.")
    d = DeclarationRow(
        id=uuid4().hex, borrower_id=borrower_id, kind=body.kind, amount_paisa=paisa(body.amount),
        frequency=body.frequency, lender=body.lender, remaining_instalments=body.remaining_instalments,
        earner=body.earner, source=body.source, declared_by=body.declared_by, declared_at=datetime.now(UTC),
    )
    db.add(d)
    db.commit()
    return to_declaration(d)


@router.get("/{borrower_id}/declarations", response_model=list[Declaration],
            response_model_by_alias=True, response_model_exclude_none=True)
def list_declarations(borrower_id: str, db: Db):
    _require_borrower(db, borrower_id)
    rows = db.scalars(
        select(DeclarationRow).where(DeclarationRow.borrower_id == borrower_id)
        .order_by(DeclarationRow.declared_at, DeclarationRow.id)
    )
    return [to_declaration(d) for d in rows]
