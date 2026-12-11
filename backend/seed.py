import argparse
import json
from datetime import date
from pathlib import Path

from sqlalchemy.orm import Session

from app.db import dhaka_today, engine
from app.models import Base, Borrower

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
    print(f"Seeded {n} borrowers, dates shifted to {today}.")


if __name__ == "__main__":
    main()
