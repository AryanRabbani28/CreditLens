import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel


class CamelModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class NextInstalment(CamelModel):
    date: datetime.date
    amount: int


class BorrowerSummary(CamelModel):
    id: str
    name: str
    occupation: str
    area: str
    status: Literal["healthy", "watch", "alert", "stale", "insufficient_evidence", "new"]
    last_updated: datetime.date
    days_since_update: int
    open_alerts: int
    next_instalment: NextInstalment | None = None
    lean_weeks_next4: int
    synthetic: bool


class ConsentRecord(CamelModel):
    id: str
    scope: Literal["statements", "ledger", "passport"]
    given_by: Literal["borrower", "officer"]
    given_at: datetime.datetime


class DocumentWarning(CamelModel):
    code: str
    page: int | None = None
    row_index: int | None = None


class DocumentSummary(CamelModel):
    document_id: str
    page_count: int
    row_count: int
    date_from: datetime.date
    date_to: datetime.date
    warnings: list[DocumentWarning]
