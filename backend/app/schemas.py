import datetime
from decimal import Decimal
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_serializer
from pydantic.alias_generators import to_camel


class CamelModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


def taka(paisa: int) -> float:
    """The one paisa-to-taka conversion; engine and DB hold integer paisa, the API returns taka."""
    return paisa / 100


def paisa(taka_amount) -> int:
    return round(taka_amount * 100)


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


class Declaration(CamelModel):
    id: str
    borrower_id: str
    kind: Literal["household_expense", "business_expense", "obligation", "other_income"]
    amount: float  # taka
    frequency: Literal["weekly", "monthly"]
    lender: str | None = None
    remaining_instalments: int | None = None
    earner: Literal["spouse", "child", "parent", "other"] | None = None
    source: Literal["wage", "remittance", "allowance", "other"] | None = None
    declared_by: Literal["borrower", "officer"]
    declared_at: datetime.datetime


class PolicySettings(CamelModel):
    version: str
    created_at: datetime.datetime | None  # null for the built-in defaults
    buffer_pct: float
    cap_pct: float
    cap_abs: float | None  # taka
    min_instalment: float
    max_instalment: float
    max_weekly_shift: float
    tenor_min_weeks: int
    tenor_max_weeks: int


class ModelInfo(CamelModel):
    id: str
    version: str


class ForecastHistoryPoint(CamelModel):
    week_start: datetime.date
    value: float  # taka
    provenance: Literal["observed"]


class ForecastPointOut(CamelModel):
    week_start: datetime.date
    horizon: int
    p25: float  # taka
    p50: float
    p75: float
    baseline: float  # recent median
    baseline_seasonal: float | None
    zone: Literal["actionable", "higher_uncertainty", "illustrative"]
    band: Literal["empirical", "insufficient_residuals"]
    provenance: Literal["forecast"]


class ForecastResponse(CamelModel):
    history_weeks: int
    model: ModelInfo
    history: list[ForecastHistoryPoint]
    points: list[ForecastPointOut]


class TracedValue(CamelModel):
    value: float
    unit: Literal["BDT", "weeks", "percent", "count"]
    provenance: Literal["observed", "declared", "inferred", "forecast"]
    refs: list[dict[str, Any]]  # SourceRef, already camelCase


class AffordabilityStep(CamelModel):
    key: str
    label: str
    kind: Literal["start", "plus", "minus", "subtotal", "cap", "result"]
    value: TracedValue
    note: str | None = None


class InstalmentLine(CamelModel):
    lender: str
    weekly_amount: float  # taka
    provenance: Literal["observed", "declared"]
    excluded: bool
    reason: str | None = None


class Affordability(CamelModel):
    status: Literal["ok", "insufficient_evidence"]
    message: str | None = None
    missing: list[str] | None = None
    steps: list[AffordabilityStep] | None = None
    recommended_max_instalment: TracedValue | None = None
    instalment_lines: list[InstalmentLine] | None = None
    policy_version: str


class ScheduleWeek(CamelModel):
    week_start: datetime.date
    instalment: float  # taka
    capacity_p25: float  # taka; that week's P25 business income minus the affordability deductions
    pressure: bool


class ScheduleTotals(CamelModel):
    principal: float
    service_charge: float
    total_repayment: float
    maturity: datetime.date


class ScheduleOption(CamelModel):
    kind: Literal["rigid", "fitted"]
    weeks: list[ScheduleWeek]
    totals: ScheduleTotals
    pressure_weeks: int


class ScheduleResult(CamelModel):
    feasible: bool
    rigid: ScheduleOption
    fitted: ScheduleOption | None = None
    constraints: list[str]
    message: str | None = None  # set when no schedule within lender limits avoids pressure weeks
    policy_version: str


class LoanTermsOut(CamelModel):
    principal: float  # taka
    service_charge: float
    tenor_weeks: int


class DecisionTerms(CamelModel):
    amount: float  # taka
    instalment: float  # taka, weekly
    schedule: Literal["rigid", "fitted"]


class DecisionOut(CamelModel):
    id: str
    borrower_id: str
    at: datetime.datetime
    officer: str
    loan: LoanTermsOut
    recommendation: DecisionTerms | None  # computed server-side; absent when evidence was insufficient
    outcome: Literal["approve", "modify", "decline"]
    final: DecisionTerms | None = None  # modify only
    reason_code: str | None = None
    reason_text: str | None = None
    is_override: bool
    policy_version: str


class CorrectionOut(CamelModel):
    from_: str = Field(alias="from")
    to: str
    by: str
    at: datetime.datetime
    note: str | None = None

    @model_serializer(mode="wrap")
    def _omit_empty_note(self, handler):
        out = handler(self)
        if out.get("note") is None:
            out.pop("note", None)
        return out


class TransactionOut(CamelModel):
    id: str
    date: datetime.date
    description: str
    amount: float  # taka
    direction: Literal["in", "out"]
    category: str  # effective: the latest correction, else the original
    category_confidence: float | None
    category_reason: str | None
    provenance: Literal["observed", "declared", "inferred", "forecast"]
    source: dict[str, Any]  # SourceRef (statement_row), already camelCase
    flags: list[str]
    corrections: list[CorrectionOut]


class StatementPageOut(CamelModel):
    document_id: str
    page: int
    image_url: str  # relative to the API base
    width_pt: float
    height_pt: float
    pii_boxes: list[list[float]]


class WeeklyPointOut(CamelModel):
    week_start: datetime.date
    inflow: TracedValue
    outflow: TracedValue
    net: TracedValue
    lean: bool


class MonthlyPointOut(CamelModel):
    month_start: datetime.date
    inflow: TracedValue
    outflow: TracedValue
    net: TracedValue


class EvidenceSummary(CamelModel):
    avg_weekly_income: TracedValue | None
    volatility: TracedValue | None
    lean_weeks: TracedValue | None
    obligations: TracedValue | None


class Coverage(CamelModel):
    observed: float
    declared: float


class EvidenceMap(CamelModel):
    date_from: datetime.date | None
    date_to: datetime.date | None
    weeks_of_records: int
    lean_threshold: float | None  # taka
    coverage: Coverage | None
    weekly: list[WeeklyPointOut]
    monthly: list[MonthlyPointOut]
    summary: EvidenceSummary


class LedgerPhotoOut(CamelModel):
    # Seeded pages have no url: the screen draws a labelled AI-generated placeholder instead.
    id: str
    width: int
    height: int
    taken_at: datetime.datetime
    synthetic: bool
    url: str | None = Field(default=None, exclude_if=lambda v: v is None)  # only uploaded pages have one


class LedgerMarker(CamelModel):
    x: float
    y: float


class LedgerEntryOut(CamelModel):
    id: str
    photo_id: str
    n: int
    date: datetime.date
    amount: float  # taka
    type: Literal["income", "expense", "credit_given", "repayment_received"]
    note: str | None
    marker: LedgerMarker
    provenance: Literal["declared"]
    reading: "LedgerReadingRecord | None" = None  # what the digit model read, when it was used


class LedgerReadingRecord(CamelModel):
    text: str
    confidence: float
    model: str


Box = Annotated[list[Annotated[float, Field(ge=0, le=1)]], Field(min_length=4, max_length=4)]  # x0, y0, x1, y1


class LedgerReadIn(CamelModel):
    box: Box


class DigitRead(CamelModel):
    digit: int
    confidence: float
    box: list[float]  # 0-1 of the officer's box


class ReaderModelOut(CamelModel):
    name: str
    test_accuracy: float


class LedgerReadOut(CamelModel):
    text: str
    value: int | None
    confidence: float
    digits: list[DigitRead]
    model: ReaderModelOut


class LedgerReadingIn(CamelModel):
    text: str = Field(pattern=r"^\d{0,12}$")
    confidence: float = Field(ge=0, le=1)
    model: Literal["bangla_amounts", "bangla_digits"] = "bangla_digits"  # the reader that produced this text


class LedgerEntryIn(CamelModel):
    date: datetime.date
    amount: float = Field(gt=0, le=10_000_000)  # taka, as the officer confirmed it
    type: Literal["income", "expense", "credit_given", "repayment_received"]
    note: str | None = Field(default=None, max_length=200)
    box: Box
    reading: LedgerReadingIn | None = None


class LedgerOut(CamelModel):
    photos: list[LedgerPhotoOut]
    entries: list[LedgerEntryOut]


class ReasonOut(CamelModel):
    en: str
    bn: str


class ReconDigitalSide(CamelModel):
    id: str
    date: datetime.date
    amount: float  # taka
    direction: Literal["in", "out"]
    description: str
    provenance: Literal["observed"]
    source: dict[str, Any]  # SourceRef (statement_row)


class ReconLedgerSide(CamelModel):
    id: str
    n: int
    date: datetime.date
    amount: float  # taka
    type: Literal["income", "expense", "credit_given", "repayment_received"]
    note: str | None
    provenance: Literal["declared"]
    source: dict[str, Any]  # SourceRef (ledger_entry)


class ReconCandidate(CamelModel):
    id: str
    score: float
    days_apart: int
    reasons: list[ReasonOut]
    digital: ReconDigitalSide
    ledger: ReconLedgerSide
    status: Literal["pending", "confirmed", "rejected"]
    decided_by: str | None
    decided_at: datetime.datetime | None


class ReconSummary(CamelModel):
    date_from: datetime.date
    date_to: datetime.date
    digital_income: TracedValue
    ledger_income: TracedValue
    confirmed_duplicates: TracedValue
    reconciled_income: TracedValue


class Reconciliation(CamelModel):
    candidates: list[ReconCandidate]
    summary: ReconSummary | None


class AlertWeek(CamelModel):
    week_start: datetime.date
    instalment: float  # taka, as agreed in the decision
    capacity_p25: float  # taka, from today's forecast


class AlertOut(CamelModel):
    id: str  # "<type>:<triggered date>"; alerts are computed on request, not stored
    type: Literal["pressure_week", "stale_records"]
    triggered_at: datetime.date
    message: ReasonOut  # {en, bn}
    rule: ReasonOut  # the rule that fired, with threshold and window
    facts: list[ReasonOut]  # the computed facts the text was built from
    refs: list[dict[str, Any]]  # SourceRef, at least one
    weeks: list[AlertWeek] | None = None  # pressure_week only


class ChangeLineOut(CamelModel):
    key: Literal["records", "recommended", "capacity", "pressure"]
    area: ReasonOut
    before: ReasonOut
    after: ReasonOut
    tone: Literal["info", "warning", "critical", "positive"]
    refs: list[dict[str, Any]]  # SourceRef, at least one
    value: float | None  # the new figure: taka for BDT; None without evidence
    unit: Literal["BDT", "count", "weeks"]


class WeekReplay(CamelModel):
    document: DocumentSummary
    changes: list[ChangeLineOut]


class DemoReset(CamelModel):
    borrowers: int


class ModelOut(CamelModel):
    id: Literal["recent_median", "seasonal_naive_event", "residual_quantile_p50"]
    kind: Literal["baseline", "quantile"]
    version: str | None = None


class AccuracyOut(CamelModel):
    model_id: str
    horizon: Literal["1-4", "5-12"]
    metric: Literal["mae_bdt"]  # mean absolute error of weekly business income, taka
    value: float


class CalibrationOut(CamelModel):
    quantile: Literal["p25", "p50", "p75"]
    target: float  # share of held-out weeks that should have actual income above the quantile
    observed: float  # share that did


class PressureOut(CamelModel):
    rule: Literal["p25", "recent_median"]  # forecast compared with the week's deductions
    horizon: Literal["1-4", "5-12"]
    recall: float | None  # None when there was nothing to measure
    precision: float | None
    pressure_weeks: int  # held-out weeks that were short of cash
    flagged_weeks: int  # held-out weeks the rule flagged


class ReaderResultOut(CamelModel):
    model: Literal["bangla_amounts", "bangla_digits"]
    in_use: bool  # the one the read endpoint runs
    test_unit: Literal["amount", "digit"]  # what `test` counts: whole synthetic amounts or single digits read exactly
    test: float  # share right on BanglaLekha-Isolated writers the model never saw
    real_exact: int | None  # team-written amounts read exactly; None = not measured
    real_confident: int | None  # of those, readings at confidence >= 0.75
    real_confident_right: int | None


class LedgerReaderCardOut(CamelModel):
    """Halkhata reader: dataset test scores and a small team-written photo test (models/halkhata_real_test.json)."""

    evaluated_at: datetime.date | None  # photo test date; None = not measured
    pages: int
    amounts: int
    readers: list[ReaderResultOut]


class ModelCardOut(CamelModel):
    """Measured on synthetic borrowers only (eval/results.json). evaluated_at None = evaluation pending."""

    synthetic: bool
    evaluated_at: datetime.date | None
    commit: str | None  # engine code commit the evaluation ran on
    engine_clean: bool | None  # False if app/engine had uncommitted changes at the run
    seeds: list[int] | None  # [first, last] pre-registered eval seed
    borrowers: int
    weeks: int
    forecast_points: int
    data_start: datetime.date | None
    data_end: datetime.date | None
    models: list[ModelOut]
    accuracy: list[AccuracyOut]
    calibration: list[CalibrationOut]
    pressure: list[PressureOut]
    ledger_reader: LedgerReaderCardOut | None = None  # None when no reader model is installed


PassportField = Literal["income", "lean", "obligations", "history", "identity"]


class PassportShareOut(CamelModel):
    id: str
    fields: list[PassportField]
    created_at: datetime.datetime
    expires_at: datetime.datetime
    revoked_at: datetime.datetime | None
    status: Literal["active", "expired", "revoked"]
    views: int
    access_log: list[dict[str, datetime.datetime]]  # [{at}], newest first; nothing about the viewer


class PassportShareCreated(PassportShareOut):
    token: str  # returned once, at creation; only its hash is stored


class PassportFigure(CamelModel):
    id: PassportField
    provenance: Literal["observed", "declared", "inferred"]
    value: float | None = None  # taka a week for BDT, a count for weeks; None without statement records
    unit: Literal["BDT", "weeks"] | None = None
    of: int | None = None  # weeks of records the figure covers
    name: str | None = None  # identity only
    area: str | None = None


class PublicPassportOut(CamelModel):
    synthetic: bool
    shared_at: datetime.datetime
    expires_at: datetime.datetime
    as_of: datetime.date | None  # newest statement row
    figures: list[PassportFigure]


Taka2 = Annotated[Decimal, Field(decimal_places=2, max_digits=12)]  # taka with at most 2 decimals, like the schedule endpoint


class AskLoan(CamelModel):
    principal: Annotated[Taka2, Field(gt=0)]
    service_charge: Annotated[Taka2, Field(ge=0)]
    tenor_weeks: Annotated[int, Field(ge=1)]


class AskRequest(CamelModel):
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
    lang: Literal["en", "bn"]
    loan: AskLoan


class AskFact(CamelModel):
    id: str  # "f0" is the loan under assessment
    text: ReasonOut  # built by our code from engine output, never by the LLM


class AskToolCall(CamelModel):
    name: Literal["get_assessment", "try_loan_terms", "get_alerts"]
    label: ReasonOut
    fact_ids: list[str]


class AskSentence(CamelModel):
    text: str
    fact_ids: list[str]


class AskChecks(CamelModel):
    sentences: int
    verified: int


class AskAnswer(CamelModel):
    status: Literal["verified", "unverified", "declined"]
    reason: Literal["UNCITED_SENTENCE", "UNKNOWN_FACT", "UNKNOWN_NUMBER", "NUMBER_WORD", "BANNED_PHRASE",
                    "WRONG_LANGUAGE", "NO_ANSWER"] | None = None
    decline_reason: Literal["decision", "out_of_scope"] | None = None
    source: Literal["live", "saved"]
    lang: Literal["en", "bn"]
    sentences: list[AskSentence]
    facts: list[AskFact]
    tool_calls: list[AskToolCall]
    checks: AskChecks
    model: str
    latency_ms: int
    tokens: int | None
    answered_at: datetime.datetime
