import json
from datetime import date

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.models import Borrower
from seed import FIXTURE, run, shift_dates

TODAY = date(2026, 12, 21)


def make_engine():
    return create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})


def test_shift_dates():
    raw = json.loads(FIXTURE.read_text(encoding="utf-8"))["borrowers"]
    before = json.dumps(raw)
    by_id = {b["id"]: b for b in shift_dates(raw, TODAY)}
    assert by_id["rina"]["lastUpdated"] == "2026-12-21"
    assert by_id["nasima"]["lastUpdated"] == "2026-11-28"
    assert by_id["rina"]["nextInstalment"]["date"] == "2026-12-25"
    assert "nextInstalment" not in by_id["ayesha"]
    assert json.dumps(raw) == before


def test_run_is_idempotent():
    engine = make_engine()
    assert run(engine, reset=True, today=TODAY) == 8
    with Session(engine) as s:
        assert len(s.scalars(select(Borrower)).all()) == 8
        assert s.get(Borrower, "ayesha").next_instalment_date is None
    run(engine, reset=False, today=TODAY)
    with Session(engine) as s:
        assert len(s.scalars(select(Borrower)).all()) == 8


def test_status_check_constraint():
    engine = make_engine()
    run(engine, reset=True, today=TODAY)
    with Session(engine) as s:
        s.add(
            Borrower(
                id="x", name="x", occupation="x", area="x", status="risky",
                last_updated=TODAY, open_alerts=0, lean_weeks_next4=0, synthetic=True,
            )
        )
        with pytest.raises(IntegrityError):
            s.commit()
