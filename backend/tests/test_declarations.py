import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Declaration

URL = "/borrowers/rina/declarations"
HH = {"kind": "household_expense", "amount": 5250, "frequency": "weekly", "declaredBy": "officer"}


def test_create_and_list_oldest_first(env):
    client, engine = env
    r = client.post(URL, json=HH)
    assert r.status_code == 201
    body = r.json()
    assert set(body) == {"id", "borrowerId", "kind", "amount", "frequency", "declaredBy", "declaredAt"}
    assert body["borrowerId"] == "rina" and body["amount"] == 5250 and body["declaredAt"]
    ob = {"kind": "obligation", "amount": 1500.5, "frequency": "weekly", "lender": "ASA",
          "remainingInstalments": 10, "declaredBy": "borrower"}
    r2 = client.post(URL, json=ob)
    assert r2.status_code == 201
    assert r2.json()["amount"] == 1500.5 and r2.json()["lender"] == "ASA" and r2.json()["remainingInstalments"] == 10
    oi = {"kind": "other_income", "amount": 3000, "frequency": "monthly", "earner": "spouse",
          "source": "remittance", "declaredBy": "borrower"}
    assert client.post(URL, json=oi).json()["source"] == "remittance"
    listed = client.get(URL).json()
    assert [d["kind"] for d in listed] == ["household_expense", "obligation", "other_income"]
    assert listed[0]["id"] == body["id"]
    with Session(engine) as s:
        row = s.scalars(select(Declaration).where(Declaration.id == r2.json()["id"])).one()
        assert row.amount_paisa == 150050  # stored as integer paisa


def test_list_empty(env):
    client, _ = env
    assert client.get(URL).json() == []


@pytest.mark.parametrize("over", [
    {"amount": 0}, {"amount": -5}, {"amount": 10.123}, {"kind": "salary"}, {"frequency": "daily"},
    {"declaredBy": "bot"}, {"remainingInstalments": -1, "kind": "obligation"},
    {"lender": "ASA"},  # household_expense must not carry a lender
    {"remainingInstalments": 3},
    {"earner": "spouse"}, {"source": "wage"},
    {"kind": "obligation", "earner": "spouse"},
    {"kind": "other_income", "lender": "ASA"},
    {"kind": "other_income", "earner": "uncle"},
    {"name": "Karim"},  # earner is a role; no free-text name is accepted
])
def test_validation_failures(env, over):
    client, engine = env
    r = client.post(URL, json={**HH, **over})
    assert r.status_code == 422 and r.json()["error"]["code"] == "VALIDATION_ERROR"
    assert r.json()["error"]["message"]
    with Session(engine) as s:
        assert s.scalars(select(Declaration)).all() == []


def test_unknown_borrower(env):
    client, _ = env
    for r in (client.post("/borrowers/nobody/declarations", json=HH), client.get("/borrowers/nobody/declarations")):
        assert r.status_code == 404 and r.json()["error"]["code"] == "BORROWER_NOT_FOUND"
