import argparse
import json
from dataclasses import replace
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import dhaka_today, engine
from app.engine.statement_pdf import render_statement, statement_rows
from app.engine.synth import demo_profiles, plan_weeks, to_transactions
from app.models import (
    Base,
    Borrower,
    Consent,
    Declaration,
    Document,
    LedgerEntry,
    LedgerPhoto,
)
from app.routers.documents import ingest_statement

FIXTURE = Path(__file__).resolve().parent.parent / "docs/design-system/assets/Fixtures/portfolio.json"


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


def seed_rina_evidence(session: Session, today: date) -> None:
    """Synthetic consent, 16-week statement and declarations for Rina only; Ayesha stays without evidence.

    Separate from run() so tests that upload their own statements for Rina start from a clean slate.
    """
    if session.scalar(select(Document.id).where(Document.borrower_id == "rina").limit(1)) is not None:
        return
    now = datetime.now(UTC)
    session.add(Consent(id=uuid4().hex, borrower_id="rina", scope="statements", given_by="borrower", given_at=now))
    session.commit()

    # Demo-only income: at the profile's 7,500 a week Rina has no capacity once supplier costs count, and the demo
    # needs a positive recommendation. Fixtures and the sampler keep the original profile.
    profile = replace(next(p for p in demo_profiles() if p.borrower_id == "rina"), base_weekly_income_taka=12000)
    last_sunday = today - timedelta(days=(today.weekday() + 1) % 7)
    start = last_sunday - timedelta(days=6, weeks=15)  # the 16 weeks end on last_sunday
    seed = 21
    rows = statement_rows(to_transactions(profile, plan_weeks(profile, start, 16, seed), seed), seed)
    first, last = rows[0].when.date(), rows[-1].when.date()
    pdf, _ = render_statement(
        rows, name="RINA SYNTHETIC", account="01000000001", period=(first, last),
        issued=datetime.combine(last + timedelta(days=1), time(16, 5)), password=None,
    )
    ingest_statement(session, "rina", pdf, None)

    def declare(kind, taka, **extra):
        session.add(Declaration(id=uuid4().hex, borrower_id="rina", kind=kind, amount_paisa=taka * 100,
                                frequency="weekly", declared_by="borrower", declared_at=now, **extra))

    declare("household_expense", profile.household_weekly_taka)
    declare("obligation", profile.instalment_taka, lender="NGO loan", remaining_instalments=18)
    declare("other_income", 2000, earner="spouse", source="wage")

    session.add(Consent(id=uuid4().hex, borrower_id="rina", scope="ledger", given_by="borrower", given_at=now))
    photo = LedgerPhoto(id=uuid4().hex, borrower_id="rina", width=600, height=800, synthetic=True,
                        taken_at=datetime.combine(last_sunday, time(18, 30), tzinfo=UTC))
    session.add(photo)
    for n, (day, paisa, kind, note) in enumerate(sorted(ledger_lines(rows, last_sunday)), start=1):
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
    rows = shift_dates(json.loads(FIXTURE.read_text(encoding="utf-8"))["borrowers"], today)
    with Session(engine) as session:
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


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--reset", action="store_true", help="drop and recreate tables first")
    args = parser.parse_args()
    today = dhaka_today()
    n = run(engine, args.reset, today)
    with Session(engine) as session:
        seed_rina_evidence(session, today)
    print(f"Seeded {n} borrowers, dates shifted to {today}.")


if __name__ == "__main__":
    main()
