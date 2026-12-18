from datetime import date

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import LedgerEntry, LedgerPhoto
from seed import seed_rina_evidence
from tests.test_schedule_api import rina

DIRECTION = {"income": "in", "repayment_received": "in", "expense": "out", "credit_given": "out"}


def test_rina_ledger_is_seeded_and_declared(env):
    client = rina(env)
    r = client.get("/borrowers/rina/ledger")
    assert r.status_code == 200
    body = r.json()
    assert len(body["photos"]) == 1
    photo = body["photos"][0]
    assert "url" not in photo  # no real photo: the screen draws the labelled AI-generated placeholder
    assert photo["synthetic"] is True and photo["width"] == 600 and photo["height"] == 800
    entries = body["entries"]
    assert len(entries) == 7
    assert [e["n"] for e in entries] == list(range(1, 8))
    assert [e["date"] for e in entries] == sorted(e["date"] for e in entries)
    for e in entries:
        assert e["provenance"] == "declared"  # a photo shows what was written, not that it is true
        assert e["photoId"] == photo["id"]
        assert 0 <= e["marker"]["x"] <= 1 and 0 <= e["marker"]["y"] <= 1
        assert e["amount"] > 0 and e["type"] in DIRECTION


def test_some_ledger_entries_match_statement_rows(env):
    """Reconciliation needs real candidates: same amount, same direction, dates at most 2 days apart."""
    client = rina(env)
    entries = client.get("/borrowers/rina/ledger").json()["entries"]
    txs = client.get("/borrowers/rina/transactions").json()

    def matches(e):
        d = date.fromisoformat(e["date"])
        return [t for t in txs if t["amount"] == e["amount"] and t["direction"] == DIRECTION[e["type"]]
                and abs((date.fromisoformat(t["date"]) - d).days) <= 2]

    matched = [e for e in entries if matches(e)]
    assert len(matched) == 3
    assert {e["type"] for e in matched} == {"income", "expense"}
    assert any(date.fromisoformat(e["date"]) != date.fromisoformat(matches(e)[0]["date"]) for e in matched)
    assert len(entries) - len(matched) == 4  # cash entries the statement cannot show


def test_ledger_seed_is_idempotent(env):
    client, engine = env
    for _ in range(2):
        with Session(engine) as s:
            seed_rina_evidence(s, date(2026, 12, 21))
    assert len(client.get("/borrowers/rina/ledger").json()["entries"]) == 7


def test_ledger_empty_and_unknown_borrower(env):
    client, _ = env
    assert client.get("/borrowers/ayesha/ledger").json() == {"photos": [], "entries": []}
    r = client.get("/borrowers/nobody/ledger")
    assert r.status_code == 404 and r.json()["error"]["code"] == "BORROWER_NOT_FOUND"


def test_ledger_stops_when_consent_withdrawn(env):
    client = rina(env)
    assert client.delete("/borrowers/rina/consent/ledger").status_code == 204
    r = client.get("/borrowers/rina/ledger")
    assert r.status_code == 403
    assert r.json()["error"] == {"code": "CONSENT_WITHDRAWN", "message": "Ledger consent was withdrawn.", "details": {}}
    assert client.get("/borrowers/rina/transactions").status_code == 200  # statement consent is separate


def test_ledger_entry_can_only_be_declared(env):
    rina(env)
    _, engine = env
    with Session(engine) as s:
        e = s.scalars(select(LedgerEntry)).first()
        e.provenance = "observed"
        with pytest.raises(IntegrityError):
            s.commit()
    with Session(engine) as s:
        assert s.scalars(select(LedgerPhoto)).one().borrower_id == "rina"
