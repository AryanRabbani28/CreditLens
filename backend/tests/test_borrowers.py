from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db import dhaka_today, get_db
from app.main import app
from seed import run, seed_portfolio_evidence

TODAY = date(2026, 12, 21)
KEYS = {
    "id", "name", "occupation", "area", "status", "lastUpdated", "daysSinceUpdate",
    "openAlerts", "nextInstalment", "leanWeeksNext4", "synthetic",
}


@pytest.fixture(scope="module")
def client():
    engine = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
    run(engine, reset=True, today=TODAY)
    with Session(engine) as s:
        seed_portfolio_evidence(s, TODAY)

    def _db():
        with Session(engine) as s:
            yield s

    app.dependency_overrides[get_db] = _db
    app.dependency_overrides[dhaka_today] = lambda: TODAY
    yield TestClient(app)
    app.dependency_overrides.clear()


def check_rina(b):
    assert set(b) == KEYS
    assert b["lastUpdated"] == "2026-12-21" and b["daysSinceUpdate"] == 0
    assert date.fromisoformat(b["nextInstalment"]["date"]) >= TODAY and b["nextInstalment"]["amount"] == 1500


def test_list(client):
    r = client.get("/borrowers")
    items = r.json()
    assert r.status_code == 200 and len(items) == 8
    ids = [b["id"] for b in items]
    assert ids == sorted(ids)
    check_rina(next(b for b in items if b["id"] == "rina"))


def test_status_is_derived_from_the_evidence(client):
    by_id = {b["id"]: b for b in client.get("/borrowers").json()}
    assert {i: b["status"] for i, b in by_id.items() if i != "rina"} == {
        "moriom": "alert", "shahana": "healthy", "nasima": "stale", "ayesha": "insufficient_evidence",
        "kulsum": "healthy", "jahanara": "watch", "rokeya": "new",
    }
    assert by_id["rina"]["status"] in ("watch", "healthy")
    assert {b["status"] for b in by_id.values()} == {"healthy", "watch", "alert", "stale", "insufficient_evidence", "new"}
    assert by_id["moriom"]["openAlerts"] >= 1
    assert by_id["nasima"]["openAlerts"] == 1 and by_id["nasima"]["daysSinceUpdate"] > 14
    assert by_id["jahanara"]["leanWeeksNext4"] > 0 and by_id["kulsum"]["leanWeeksNext4"] == 0
    assert by_id["rokeya"]["openAlerts"] == 0 and "nextInstalment" not in by_id["rokeya"]
    assert "nextInstalment" not in by_id["ayesha"] and by_id["ayesha"]["openAlerts"] == 0
    for b in by_id.values():  # the list and the single-borrower endpoint agree
        assert client.get(f"/borrowers/{b['id']}").json() == b


def test_moriom_summary_matches_her_alerts_page(client):
    assert len(client.get("/borrowers/moriom/alerts").json()) == client.get("/borrowers/moriom").json()["openAlerts"]
    assert client.get("/borrowers/rokeya/alerts").json() == []


def test_ayesha_has_a_short_statement_only(client):
    assert client.get("/borrowers/ayesha/affordability").json()["status"] == "insufficient_evidence"
    assert client.get("/borrowers/ayesha/forecast").status_code == 422


def test_get_one(client):
    r = client.get("/borrowers/rina")
    assert r.status_code == 200
    check_rina(r.json())


def test_not_found(client):
    r = client.get("/borrowers/nobody")
    assert r.status_code == 404
    err = r.json()["error"]
    assert err["code"] == "BORROWER_NOT_FOUND" and err["message"] and err["details"] == {"id": "nobody"}
