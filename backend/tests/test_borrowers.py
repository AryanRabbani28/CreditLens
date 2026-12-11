from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db import dhaka_today, get_db
from app.main import app
from seed import run

TODAY = date(2026, 12, 21)
KEYS = {
    "id", "name", "occupation", "area", "status", "lastUpdated", "daysSinceUpdate",
    "openAlerts", "nextInstalment", "leanWeeksNext4", "synthetic",
}


@pytest.fixture(scope="module")
def client():
    engine = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
    run(engine, reset=True, today=TODAY)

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
    assert b["nextInstalment"] == {"date": "2026-12-25", "amount": 1500}


def test_list(client):
    r = client.get("/borrowers")
    items = r.json()
    assert r.status_code == 200 and len(items) == 8
    ids = [b["id"] for b in items]
    assert ids == sorted(ids)
    by_id = {b["id"]: b for b in items}
    check_rina(by_id["rina"])
    assert by_id["nasima"]["daysSinceUpdate"] == 23 and by_id["nasima"]["status"] == "stale"
    assert "nextInstalment" not in by_id["ayesha"]


def test_get_one(client):
    r = client.get("/borrowers/rina")
    assert r.status_code == 200
    check_rina(r.json())


def test_not_found(client):
    r = client.get("/borrowers/nobody")
    assert r.status_code == 404
    err = r.json()["error"]
    assert err["code"] == "BORROWER_NOT_FOUND" and err["message"] and err["details"] == {"id": "nobody"}
