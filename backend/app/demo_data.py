"""Synthetic demo data: the portfolio fixture and every borrower's evidence. Used by seed.py and the /demo endpoints."""
import json
from dataclasses import replace
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import DHAKA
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
from app.routers.decisions import DecisionIn, create_decision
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


def statement_pdf(rows, borrower_id: str) -> bytes:
    """A synthetic bKash statement with the borrower's own synthetic name and account number."""
    n = [p.borrower_id for p in demo_profiles()].index(borrower_id) + 1
    first, last = rows[0].when.date(), rows[-1].when.date()
    pdf, _ = render_statement(
        rows, name=f"{borrower_id.upper()} SYNTHETIC", account=f"0100000000{n}", period=(first, last),
        issued=datetime.combine(last + timedelta(days=1), time(9, 5)), password=None,
    )
    return pdf


def seed_rina_evidence(session: Session, today: date) -> None:
    """Synthetic consent, 16-week statement, declarations and ledger page for Rina.

    Separate from run() so tests that upload their own statements for Rina start from a clean slate.
    """
    if session.scalar(select(Document.id).where(Document.borrower_id == "rina").limit(1)) is not None:
        return
    now = datetime.now(UTC)
    stamp = datetime.combine(today, time(9), DHAKA)  # declared on the seed day, so lastUpdated does not follow the clock
    session.add(Consent(id=uuid4().hex, borrower_id="rina", scope="statements", given_by="borrower", given_at=now))
    session.commit()

    last_sunday = today - timedelta(days=(today.weekday() + 1) % 7)
    start = last_sunday - timedelta(days=6, weeks=16)  # 17 weeks end on last_sunday; the 17th is held back
    rows = [r for r in rina_rows(start) if r.when.date() < start + timedelta(weeks=HISTORY_WEEKS)]
    ingest_statement(session, "rina", statement_pdf(rows, "rina"), None)

    def declare(kind, taka, **extra):
        session.add(Declaration(id=uuid4().hex, borrower_id="rina", kind=kind, amount_paisa=taka * 100,
                                frequency="weekly", declared_by="borrower", declared_at=stamp, **extra))

    declare("household_expense", RINA.household_weekly_taka)
    declare("obligation", RINA.instalment_taka, lender="NGO loan", remaining_instalments=18)
    declare("other_income", 2000, earner="spouse", source="wage")

    session.add(Consent(id=uuid4().hex, borrower_id="rina", scope="ledger", given_by="borrower", given_at=now))
    ledger_sunday = last_sunday - timedelta(weeks=1)  # the last week on the statement
    photo = LedgerPhoto(id=uuid4().hex, borrower_id="rina", width=600, height=800, synthetic=True,
                        taken_at=datetime.combine(ledger_sunday, time(18, 30), tzinfo=UTC))
    session.add(photo)
    session.flush()  # the photo row must exist before its entries: Postgres checks the foreign key, SQLite tests don't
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


# RNG seed per borrower, picked so the portfolio derived at 2026-12-21 matches the intended statuses
# (see test_borrowers.py): moriom alert, nasima stale, shahana and kulsum healthy, jahanara watch, ayesha
# insufficient evidence. Rokeya has no evidence at all.
SEEDS = {"moriom": 0, "shahana": 0, "nasima": 0, "ayesha": 0, "kulsum": 0, "jahanara": 0}
WEEKS = {"ayesha": 4, "kulsum": 20}  # statement length when not HISTORY_WEEKS; Ayesha: fewer than the 8 weeks the forecast needs
LEAN_WEEKS = {"jahanara": (9, 12, 14)}  # her fixture status is watch; the profile's one early lean week does not show
NO_DECLARATIONS = {"ayesha"}
MORIOM_LOAN = {"principal": 30000, "serviceCharge": 3000, "tenorWeeks": 46}  # above what her cash flow carries


def seed_borrower_evidence(session: Session, borrower_id: str, last_updated: date, today: date) -> None:
    """Synthetic consent, statement and declarations for one borrower. The statement ends on the Sunday on or before
    `last_updated`; the declarations are dated with its last row, so that is also the borrower's lastUpdated."""
    profile = next(p for p in demo_profiles() if p.borrower_id == borrower_id)
    profile = replace(profile, lean_weeks=LEAN_WEEKS.get(borrower_id, profile.lean_weeks))
    seed = SEEDS[borrower_id]
    weeks = WEEKS.get(borrower_id, HISTORY_WEEKS)
    end = last_updated - timedelta(days=(last_updated.weekday() + 1) % 7)
    start = end - timedelta(days=6, weeks=weeks - 1)
    rows = statement_rows(to_transactions(profile, plan_weeks(profile, start, weeks, seed), seed), seed)
    session.add(Consent(id=uuid4().hex, borrower_id=borrower_id, scope="statements", given_by="borrower",
                        given_at=datetime.now(UTC)))
    session.commit()
    ingest_statement(session, borrower_id, statement_pdf(rows, borrower_id), None)
    if borrower_id in NO_DECLARATIONS:
        return
    stamp = datetime.combine(rows[-1].when.date(), time(9), DHAKA)

    def declare(kind, taka, **extra):
        session.add(Declaration(id=uuid4().hex, borrower_id=borrower_id, kind=kind, amount_paisa=taka * 100,
                                frequency="weekly", declared_by="borrower", declared_at=stamp, **extra))

    declare("household_expense", profile.household_weekly_taka)
    if profile.instalment_taka > 0:
        declare("obligation", profile.instalment_taka, lender="NGO loan", remaining_instalments=18)
    session.commit()
    if borrower_id == "moriom":
        body = DecisionIn.model_validate({
            "loan": MORIOM_LOAN, "outcome": "approve", "officer": "Demo seed (synthetic)", "reason_code": "OTHER",
            "reason_text": "Seeded synthetic example: approved above the recommendation to show a pressure alert."})
        create_decision(borrower_id, body, session, today)


def seed_portfolio_evidence(session: Session, today: date) -> None:
    """Rina's evidence, then synthetic evidence for the others, so every status on the portfolio is derived from data.

    Separate from run() so tests that upload their own statements start from a clean slate. Skips a borrower that
    already has a statement.
    """
    seed_rina_evidence(session, today)
    fixture = {b["id"]: b for b in shift_dates(json.loads(FIXTURE.read_text(encoding="utf-8"))["borrowers"], today)}
    for borrower_id in SEEDS:
        if session.scalar(select(Document.id).where(Document.borrower_id == borrower_id).limit(1)) is None:
            seed_borrower_evidence(session, borrower_id, date.fromisoformat(fixture[borrower_id]["lastUpdated"]), today)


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
    return ingest_statement(session, "rina", statement_pdf([r for r in rina_rows(start) if r.when.date() >= cut], "rina"), None)


def reset(session: Session, today: date) -> int:
    """Deletes every row (decisions, uploads, corrections included) and loads the seed again."""
    for table in reversed(Base.metadata.sorted_tables):
        session.execute(table.delete())
    session.commit()
    n = seed_borrowers(session, today)
    seed_portfolio_evidence(session, today)
    return n
