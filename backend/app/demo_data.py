"""Synthetic demo data: the portfolio fixture and Rina's evidence. Used by seed.py and the /demo endpoints."""
import json
from dataclasses import replace
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.engine.statement_pdf import render_statement, statement_rows
from app.engine.synth import demo_profiles, plan_weeks, to_transactions
from app.errors import ApiError
from app.models import (
    Base,
    Borrower,
    Consent,
    Declaration,
    Document,
    LedgerEntry,
    LedgerPhoto,
    Transaction,
)
from app.routers.documents import ingest_statement
from app.schemas import DocumentSummary

FIXTURE = Path(__file__).resolve().parents[2] / "docs/design-system/assets/Fixtures/portfolio.json"


def shift_dates(borrowers: list[dict], today: date) -> list[dict]:
    """Keeps demo data fresh: the newest borrower is always "updated today" and gaps between dates stay the same."""
    offset = today - max(date.fromisoformat(b["lastUpdated"]) for b in borrowers)
    out = []
    for b in borrowers:
        b = {**b, "lastUpdated": (date.fromisoformat(b["lastUpdated"]) + offset).isoformat()}
        if "nextInstalment" in b:
            ni = b["nextInstalment"]
            b["nextInstalment"] = {**ni, "date": (date.fromisoformat(ni["date"]) + offset).isoformat()}
        out.append(b)
    return out


# Demo-only income: at the profile's 7,500 a week Rina has no capacity once supplier costs count, and the demo
# needs a positive recommendation. Fixtures and the sampler keep the original profile. Week 17 is the prepared
# lean week that the demo replays as "a new week arrives" (POST /demo/replay-week).
HISTORY_WEEKS = 16
RINA = replace(next(p for p in demo_profiles() if p.borrower_id == "rina"), base_weekly_income_taka=12000)
RINA_SEED = 21


NEW_WEEK_SALES = 0.85  # the prepared week: sales 15% below what the plan drew for it


def rina_rows(start: date):
    """Rina's 17 synthetic weeks from `start` (a Monday) as statement rows; the same rows on every call.

    Week 17's random draws come last, so scaling its sales leaves weeks 1-16 unchanged.
    """
    plan = plan_weeks(RINA, start, HISTORY_WEEKS + 1, RINA_SEED)
    income = round(plan[-1].income_paisa * NEW_WEEK_SALES / 100) * 100
    plan[-1] = replace(plan[-1], income_paisa=income,
                       business_expense_paisa=round(income / 100 * RINA.business_cost_ratio) * 100)
    return statement_rows(to_transactions(RINA, plan, RINA_SEED), RINA_SEED)


def rina_pdf(rows) -> bytes:
    first, last = rows[0].when.date(), rows[-1].when.date()
    pdf, _ = render_statement(
        rows, name="RINA SYNTHETIC", account="01000000001", period=(first, last),
        issued=datetime.combine(last + timedelta(days=1), time(9, 5)), password=None,
    )
    return pdf


def seed_rina_evidence(session: Session, today: date) -> None:
    """Synthetic consent, 16-week statement and declarations for Rina only; Ayesha stays without evidence.

    Separate from run() so tests that upload their own statements for Rina start from a clean slate.
    """
    if session.scalar(select(Document.id).where(Document.borrower_id == "rina").limit(1)) is not None:
        return
    now = datetime.now(UTC)
    session.add(Consent(id=uuid4().hex, borrower_id="rina", scope="statements", given_by="borrower", given_at=now))
    session.commit()

    last_sunday = today - timedelta(days=(today.weekday() + 1) % 7)
    start = last_sunday - timedelta(days=6, weeks=16)  # 17 weeks end on last_sunday; the 17th is held back
    rows = [r for r in rina_rows(start) if r.when.date() < start + timedelta(weeks=HISTORY_WEEKS)]
    ingest_statement(session, "rina", rina_pdf(rows), None)

    def declare(kind, taka, **extra):
        session.add(Declaration(id=uuid4().hex, borrower_id="rina", kind=kind, amount_paisa=taka * 100,
                                frequency="weekly", declared_by="borrower", declared_at=now, **extra))

    declare("household_expense", RINA.household_weekly_taka)
    declare("obligation", RINA.instalment_taka, lender="NGO loan", remaining_instalments=18)
    declare("other_income", 2000, earner="spouse", source="wage")

    session.add(Consent(id=uuid4().hex, borrower_id="rina", scope="ledger", given_by="borrower", given_at=now))
    ledger_sunday = last_sunday - timedelta(weeks=1)  # the last week on the statement
    photo = LedgerPhoto(id=uuid4().hex, borrower_id="rina", width=600, height=800, synthetic=True,
                        taken_at=datetime.combine(ledger_sunday, time(18, 30), tzinfo=UTC))
    session.add(photo)
    for n, (day, paisa, kind, note) in enumerate(sorted(ledger_lines(rows, ledger_sunday)), start=1):
        session.add(LedgerEntry(id=uuid4().hex, photo_id=photo.id, n=n, date=day, amount_paisa=paisa, type=kind,
                                note=note, marker_x=0.105, marker_y=round(0.155 + 0.1 * (n - 1), 3)))
    session.commit()


def ledger_lines(rows, last_sunday: date) -> list[tuple[date, int, str, str]]:
    """Rina's halkhata page for the last statement week: (date, paisa, type, note).

    Three lines copy bKash rows (one written a day early) so reconciliation has real candidate duplicates; four are
    cash the statement cannot show (test_ledger checks that they match no statement row).
    """
    monday = last_sunday - timedelta(days=6)
    week = [r for r in rows if r.when.date() >= monday]
    incomes = [r for r in week if r.category == "business_income"][-2:]
    supplier = [r for r in week if r.category == "business_expense"][-1]
    return [
        (incomes[0].when.date() - timedelta(days=1), incomes[0].amount_paisa, "income", "বিকাশে পেমেন্ট"),
        (incomes[1].when.date(), incomes[1].amount_paisa, "income", "বিকাশে পেমেন্ট"),
        (supplier.when.date(), supplier.amount_paisa, "expense", "মাল কেনা, বিকাশে"),
        (monday, 85_000, "income", "চা বিক্রি"),
        (monday + timedelta(days=2), 120_000, "income", "চা বিক্রি"),
        (monday + timedelta(days=3), 30_000, "credit_given", "বাকি"),
        (monday + timedelta(days=5), 45_000, "expense", "দুধ"),
    ]


def run(engine, reset: bool, today: date) -> int:
    if reset:
        Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        return seed_borrowers(session, today)


def seed_borrowers(session: Session, today: date) -> int:
    rows = shift_dates(json.loads(FIXTURE.read_text(encoding="utf-8"))["borrowers"], today)
    for b in rows:
        ni = b.get("nextInstalment")
        session.merge(
            Borrower(
                id=b["id"],
                name=b["name"],
                occupation=b["occupation"],
                area=b["area"],
                status=b["status"],
                last_updated=date.fromisoformat(b["lastUpdated"]),
                open_alerts=b["openAlerts"],
                next_instalment_date=date.fromisoformat(ni["date"]) if ni else None,
                next_instalment_amount=ni["amount"] if ni else None,
                lean_weeks_next4=b["leanWeeksNext4"],
                synthetic=b["synthetic"],
            )
        )
    session.commit()
    return len(rows)


def add_new_week(session: Session) -> DocumentSummary:
    """Puts Rina's held-back 17th week on her statement, through the same parser path as an upload."""
    first, newest = session.execute(
        select(func.min(Transaction.date), func.max(Transaction.date))
        .join(Document, Transaction.document_id == Document.id).where(Document.borrower_id == "rina")
    ).one()
    if first is None:
        raise ApiError(409, "DEMO_NOT_SEEDED", "Rina's synthetic statement is missing. Reset the demo first.")
    start = first - timedelta(days=first.weekday())
    cut = start + timedelta(weeks=HISTORY_WEEKS)
    if newest >= cut:
        raise ApiError(409, "WEEK_ALREADY_ADDED", "The prepared week is already on Rina's statement. "
                       "Reset the demo to add it again.")
    return ingest_statement(session, "rina", rina_pdf([r for r in rina_rows(start) if r.when.date() >= cut]), None)


def reset(session: Session, today: date) -> int:
    """Deletes every row (decisions, uploads, corrections included) and loads the seed again."""
    for table in reversed(Base.metadata.sorted_tables):
        session.execute(table.delete())
    session.commit()
    n = seed_borrowers(session, today)
    seed_rina_evidence(session, today)
    return n
