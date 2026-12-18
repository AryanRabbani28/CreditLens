import argparse

from sqlalchemy.orm import Session

from app.db import dhaka_today, engine
from app.demo_data import FIXTURE, run, seed_rina_evidence, shift_dates  # noqa: F401  (tests import these from here)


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
