import datetime as dt
from datetime import date, datetime

from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    ForeignKey,
    LargeBinary,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Borrower(Base):
    __tablename__ = "borrowers"
    __table_args__ = (
        CheckConstraint(
            "status IN ('healthy', 'watch', 'alert', 'stale', 'insufficient_evidence', 'new')",
            name="ck_borrowers_status",
        ),
    )

    id: Mapped[str] = mapped_column(primary_key=True)
    name: Mapped[str]
    occupation: Mapped[str]
    area: Mapped[str]
    status: Mapped[str]
    last_updated: Mapped[date]
    open_alerts: Mapped[int]
    next_instalment_date: Mapped[date | None]
    next_instalment_amount: Mapped[int | None]  # whole taka
    lean_weeks_next4: Mapped[int]
    synthetic: Mapped[bool]


class Consent(Base):
    __tablename__ = "consents"
    __table_args__ = (
        CheckConstraint("scope IN ('statements', 'ledger', 'passport')", name="ck_consents_scope"),
        CheckConstraint("given_by IN ('borrower', 'officer')", name="ck_consents_given_by"),
    )

    id: Mapped[str] = mapped_column(primary_key=True)
    borrower_id: Mapped[str] = mapped_column(ForeignKey("borrowers.id"))
    scope: Mapped[str]
    given_by: Mapped[str]
    given_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Document(Base):
    # No filename or password column on purpose: filenames can carry names, passwords are never stored.
    __tablename__ = "documents"
    __table_args__ = (
        CheckConstraint("kind IN ('bkash_pdf', 'bkash_csv')", name="ck_documents_kind"),
        UniqueConstraint("borrower_id", "sha256", name="uq_documents_borrower_sha256"),
    )

    id: Mapped[str] = mapped_column(primary_key=True)
    borrower_id: Mapped[str] = mapped_column(ForeignKey("borrowers.id"))
    kind: Mapped[str]
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    page_count: Mapped[int | None]
    sha256: Mapped[str]  # hash of the uploaded bytes, to refuse exact re-uploads; not PII


class StatementPage(Base):
    __tablename__ = "statement_pages"

    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id"), primary_key=True)
    page: Mapped[int] = mapped_column(primary_key=True)  # 1-based
    width_pt: Mapped[float]
    height_pt: Mapped[float]
    # Images live in the DB because the host's disk is wiped on restart.
    # Privacy mode must only ever serve png_masked.
    png_raw: Mapped[bytes | None] = mapped_column(LargeBinary)
    png_masked: Mapped[bytes | None] = mapped_column(LargeBinary)
    # [x0, top, x1, bottom] in PDF points, top-left origin
    pii_boxes: Mapped[list] = mapped_column(JSON, default=list)


class Transaction(Base):
    __tablename__ = "transactions"
    __table_args__ = (
        UniqueConstraint("document_id", "page", "row_index", name="uq_transactions_row"),
        CheckConstraint("amount_paisa > 0", name="ck_transactions_amount_paisa"),
        CheckConstraint("direction IN ('in', 'out')", name="ck_transactions_direction"),
        CheckConstraint("fee_paisa <= 0", name="ck_transactions_fee_paisa"),
        CheckConstraint(
            "category_confidence IS NULL OR (category_confidence >= 0 AND category_confidence <= 1)",
            name="ck_transactions_category_confidence",
        ),
        CheckConstraint(
            "provenance IN ('observed', 'declared', 'inferred', 'forecast')",
            name="ck_transactions_provenance",
        ),
    )

    id: Mapped[str] = mapped_column(primary_key=True)
    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id"))
    page: Mapped[int]
    row_index: Mapped[int]  # 0-based within the page
    # PDF points, top-left origin
    bbox_x0: Mapped[float]
    bbox_top: Mapped[float]
    bbox_x1: Mapped[float]
    bbox_bottom: Mapped[float]
    date: Mapped[date]
    time: Mapped[dt.time | None]  # time of day as printed
    description: Mapped[str]
    amount_paisa: Mapped[int]  # always positive; 1 taka = 100 paisa
    direction: Mapped[str]
    fee_paisa: Mapped[int] = mapped_column(default=0)  # zero or negative, as printed
    balance_paisa: Mapped[int | None]  # running balance as printed
    category: Mapped[str | None]
    category_confidence: Mapped[float | None]
    category_reason: Mapped[str | None]
    provenance: Mapped[str] = mapped_column(default="observed")
    # e.g. possible_lender_payment, balance_inconsistency, possible_duplicate
    flags: Mapped[list] = mapped_column(JSON, default=list)


class TransactionCorrection(Base):
    # Append-only: a recategorisation is a new row; transactions.category keeps the original.
    __tablename__ = "transaction_corrections"
    __table_args__ = (CheckConstraint("field IN ('category')", name="ck_transaction_corrections_field"),)

    id: Mapped[str] = mapped_column(primary_key=True)
    transaction_id: Mapped[str] = mapped_column(ForeignKey("transactions.id"))
    field: Mapped[str]
    from_value: Mapped[str]
    to_value: Mapped[str]
    by: Mapped[str]
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    note: Mapped[str | None]


class Declaration(Base):
    # Append-only: a correction is a new row, never an edit.
    __tablename__ = "declarations"
    __table_args__ = (
        CheckConstraint(
            "kind IN ('household_expense', 'business_expense', 'obligation', 'other_income')",
            name="ck_declarations_kind",
        ),
        CheckConstraint("amount_paisa > 0", name="ck_declarations_amount_paisa"),
        CheckConstraint("frequency IN ('weekly', 'monthly')", name="ck_declarations_frequency"),
        CheckConstraint("remaining_instalments IS NULL OR remaining_instalments >= 0", name="ck_declarations_remaining"),
        CheckConstraint(
            "earner IS NULL OR earner IN ('spouse', 'child', 'parent', 'other')", name="ck_declarations_earner"
        ),
        CheckConstraint(
            "source IS NULL OR source IN ('wage', 'remittance', 'allowance', 'other')", name="ck_declarations_source"
        ),
        CheckConstraint("declared_by IN ('borrower', 'officer')", name="ck_declarations_declared_by"),
    )

    id: Mapped[str] = mapped_column(primary_key=True)
    borrower_id: Mapped[str] = mapped_column(ForeignKey("borrowers.id"))
    kind: Mapped[str]
    amount_paisa: Mapped[int]
    frequency: Mapped[str]
    lender: Mapped[str | None]  # obligation only
    remaining_instalments: Mapped[int | None]  # obligation only
    earner: Mapped[str | None]  # other_income only: a role, never a name
    source: Mapped[str | None]  # other_income only
    declared_by: Mapped[str]
    declared_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class PolicyVersion(Base):
    # Append-only: PUT /policy adds a version, rows are never updated.
    __tablename__ = "policies"

    id: Mapped[str] = mapped_column(primary_key=True)
    version: Mapped[str] = mapped_column(unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    buffer_pct: Mapped[float]
    cap_pct: Mapped[float]
    cap_abs_paisa: Mapped[int | None]
    min_instalment_paisa: Mapped[int]
    max_instalment_paisa: Mapped[int]
    max_weekly_shift_paisa: Mapped[int]
    tenor_min_weeks: Mapped[int]
    tenor_max_weeks: Mapped[int]


class Decision(Base):
    # Append-only: no update or delete endpoint. The recommendation is computed server-side when it is recorded.
    __tablename__ = "decisions"
    __table_args__ = (
        CheckConstraint("outcome IN ('approve', 'modify', 'decline')", name="ck_decisions_outcome"),
        CheckConstraint("rec_schedule IS NULL OR rec_schedule IN ('rigid', 'fitted')", name="ck_decisions_rec_schedule"),
        CheckConstraint("final_schedule IS NULL OR final_schedule IN ('rigid', 'fitted')",
                        name="ck_decisions_final_schedule"),
    )

    id: Mapped[str] = mapped_column(primary_key=True)
    borrower_id: Mapped[str] = mapped_column(ForeignKey("borrowers.id"))
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    officer: Mapped[str]
    outcome: Mapped[str]
    principal_paisa: Mapped[int]  # the loan the officer assessed
    service_charge_paisa: Mapped[int]
    tenor_weeks: Mapped[int]
    rec_instalment_paisa: Mapped[int | None]  # null when evidence was insufficient
    rec_schedule: Mapped[str | None]
    final_amount_paisa: Mapped[int | None]  # modify only
    final_instalment_paisa: Mapped[int | None]
    final_schedule: Mapped[str | None]
    reason_code: Mapped[str | None]
    reason_text: Mapped[str | None]
    policy_version: Mapped[str]


class LedgerPhoto(Base):
    # No image column yet: upload is cut, so the seeded photo is drawn as a labelled AI-generated placeholder.
    __tablename__ = "ledger_photos"

    id: Mapped[str] = mapped_column(primary_key=True)
    borrower_id: Mapped[str] = mapped_column(ForeignKey("borrowers.id"))
    width: Mapped[int]  # pixels
    height: Mapped[int]
    taken_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    synthetic: Mapped[bool]


class LedgerEntry(Base):
    # A photo shows what was written, not that it is true: entries are declared, enforced by the database.
    __tablename__ = "ledger_entries"
    __table_args__ = (
        CheckConstraint(
            "type IN ('income', 'expense', 'credit_given', 'repayment_received')", name="ck_ledger_entries_type"
        ),
        CheckConstraint("amount_paisa > 0", name="ck_ledger_entries_amount_paisa"),
        CheckConstraint("provenance = 'declared'", name="ck_ledger_entries_provenance"),
        CheckConstraint("marker_x BETWEEN 0 AND 1 AND marker_y BETWEEN 0 AND 1", name="ck_ledger_entries_marker"),
    )

    id: Mapped[str] = mapped_column(primary_key=True)
    photo_id: Mapped[str] = mapped_column(ForeignKey("ledger_photos.id"))
    n: Mapped[int]  # line number on the page, 1-based
    date: Mapped[date]
    amount_paisa: Mapped[int]
    type: Mapped[str]
    note: Mapped[str | None]  # as written, usually Bangla
    marker_x: Mapped[float]  # 0-1 of the photo width
    marker_y: Mapped[float]
    provenance: Mapped[str] = mapped_column(default="declared")


class LedgerPhotoImage(Base):
    # An uploaded page, re-encoded without EXIF (no location or phone details). Its own table, so the deployed
    # database gets it from create_all without a reset.
    __tablename__ = "ledger_photo_images"

    photo_id: Mapped[str] = mapped_column(ForeignKey("ledger_photos.id"), primary_key=True)
    content_type: Mapped[str]
    content: Mapped[bytes] = mapped_column(LargeBinary)


class LedgerEntryReading(Base):
    # What the digit model read for an entry. The entry's amount is what the officer confirmed; keeping both
    # shows every correction, and the model never writes an entry on its own.
    __tablename__ = "ledger_entry_readings"

    entry_id: Mapped[str] = mapped_column(ForeignKey("ledger_entries.id"), primary_key=True)
    model: Mapped[str]
    model_text: Mapped[str]
    model_confidence: Mapped[float]


class ReconciliationAction(Base):
    # Append-only officer decisions on a candidate match; the latest one per match is its status (undo = pending).
    __tablename__ = "reconciliation_actions"
    __table_args__ = (
        CheckConstraint("action IN ('confirm', 'reject', 'undo')", name="ck_reconciliation_actions_action"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)  # also the order of actions
    borrower_id: Mapped[str] = mapped_column(ForeignKey("borrowers.id"))
    match_id: Mapped[str]  # "<ledger entry id>:<transaction id>"
    ledger_entry_id: Mapped[str] = mapped_column(ForeignKey("ledger_entries.id"))
    transaction_id: Mapped[str] = mapped_column(ForeignKey("transactions.id"))
    action: Mapped[str]
    by: Mapped[str]
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class PlannedInstalment(Base):
    # The weekly schedule agreed in a decision, fixed at that moment so later forecasts are compared against it
    # rather than re-fitted around. Approve: the recommended schedule; Modify: the officer's instalment each week.
    __tablename__ = "planned_instalments"
    __table_args__ = (CheckConstraint("instalment_paisa > 0", name="ck_planned_instalments_paisa"),)

    decision_id: Mapped[str] = mapped_column(ForeignKey("decisions.id"), primary_key=True)
    week_start: Mapped[date] = mapped_column(primary_key=True)  # Monday
    instalment_paisa: Mapped[int]


class PassportShare(Base):
    # A borrower's link to a summary of their own records. Only the SHA-256 of the token is stored, so a copy of the
    # database cannot open any Passport. Revoking sets revoked_at; rows are never deleted outside a demo reset.
    __tablename__ = "passport_shares"

    id: Mapped[str] = mapped_column(primary_key=True)
    borrower_id: Mapped[str] = mapped_column(ForeignKey("borrowers.id"))
    token_hash: Mapped[str] = mapped_column(unique=True)
    fields: Mapped[list] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class PassportView(Base):
    # One successful view of a share. Nothing about the viewer is stored.
    __tablename__ = "passport_views"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    share_id: Mapped[str] = mapped_column(ForeignKey("passport_shares.id"))
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class AskAnswerRow(Base):
    # A verified or declined Ask CreditLens answer, served (source "saved") only when the live Gemini call fails.
    # Holds figures and fixed text only; the question is never stored.
    __tablename__ = "ask_answers"

    id: Mapped[str] = mapped_column(primary_key=True)
    borrower_id: Mapped[str] = mapped_column(ForeignKey("borrowers.id"))
    cache_key: Mapped[str] = mapped_column(index=True)
    answer_json: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
