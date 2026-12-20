import json
from datetime import date

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.models import Borrower, Decision, Document
from seed import FIXTURE, run, seed_portfolio_evidence, shift_dates

TODAY = date(2026, 12, 21)


def make_engine():
    return create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})


def test_shift_dates():
    raw = json.loads(FIXTURE.read_text(encoding="utf-8"))["borrowers"]
    before = json.dumps(raw)
    by_id = {b["id"]: b for b in shift_dates(raw, TODAY)}
    assert by_id["rina"]["lastUpdated"] == "2026-12-21"
    assert by_id["nasima"]["lastUpdated"] == "2026-11-28"
    assert by_id["rina"]["nextInstalment"]["date"] == "2026-12-21"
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


def test_seed_loads_evidence_for_every_borrower_but_rokeya(env):
    client, engine = env
    for _ in range(2):  # the second pass must add nothing
        with Session(engine) as s:
            seed_portfolio_evidence(s, TODAY)
    assert client.get("/borrowers/rina/forecast").status_code == 200
    assert client.get("/borrowers/rina/forecast").json()["historyWeeks"] >= 8
    rina = client.get("/borrowers/rina/affordability").json()
    assert rina["status"] == "ok"
    assert rina["recommendedMaxInstalment"]["value"] >= 1000  # the demo needs a positive recommendation
    for borrower_id in ("moriom", "shahana", "nasima", "kulsum", "jahanara"):
        assert client.get(f"/borrowers/{borrower_id}/affordability").json()["status"] == "ok"
    assert client.get("/borrowers/ayesha/affordability").json()["status"] == "insufficient_evidence"
    with Session(engine) as s:
        docs = s.scalars(select(Document.borrower_id)).all()
        assert sorted(docs) == sorted(["rina", "moriom", "shahana", "nasima", "ayesha", "kulsum", "jahanara"])
        assert len(s.scalars(select(Decision)).all()) == 1  # Moriom's approved schedule
    assert client.get("/borrowers/rokeya/forecast").status_code == 422
