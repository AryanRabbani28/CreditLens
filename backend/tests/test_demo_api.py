from datetime import date

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Decision, Document
from tests.test_decisions import APPROVE, post
from tests.test_schedule_api import TODAY, rina


@pytest.fixture
def demo(env, monkeypatch):
    monkeypatch.setenv("DEMO_CONTROLS", "1")
    return rina(env), env[1]


def lines(r):
    return {c["key"]: c for c in r.json()["changes"]}


def test_demo_controls_are_off_unless_enabled(env, monkeypatch):
    monkeypatch.delenv("DEMO_CONTROLS", raising=False)
    client = rina(env)
    assert client.post("/demo/replay-week").status_code == 404
    assert client.post("/demo/reset").status_code == 404


def test_replay_adds_the_prepared_week_through_the_parser(demo):
    client, engine = demo
    before = client.get("/borrowers/rina/transactions").json()
    assert max(t["date"] for t in before) == "2026-12-13"  # the seed holds the last week back
    r = client.post("/demo/replay-week")
    assert r.status_code == 200
    doc = r.json()["document"]
    assert (doc["dateFrom"], doc["dateTo"]) >= ("2026-12-14", "2026-12-14") and doc["dateTo"] <= "2026-12-20"
    after = client.get("/borrowers/rina/transactions").json()
    new = [t for t in after if t["date"] >= "2026-12-14"]
    assert len(new) == doc["rowCount"] == len(after) - len(before)
    assert all(t["provenance"] == "observed" and date.fromisoformat(t["date"]) <= TODAY for t in new)
    with Session(engine) as db:
        assert len(db.scalars(select(Document).where(Document.borrower_id == "rina")).all()) == 2


def test_replay_reports_what_changed_with_sources(demo):
    client, _ = demo
    rec_before = client.get("/borrowers/rina/affordability").json()["recommendedMaxInstalment"]["value"]
    r = client.post("/demo/replay-week")
    c = lines(r)
    assert list(c) == ["records", "recommended", "capacity"]  # no decision yet, so no pressure line
    assert c["records"]["before"]["en"] == "to 13 Dec" and c["records"]["after"]["en"] == "to 20 Dec"
    assert c["records"]["after"]["bn"] == "২০ ডিসেম্বর পর্যন্ত"
    rec_after = client.get("/borrowers/rina/affordability").json()["recommendedMaxInstalment"]["value"]
    assert rec_after < rec_before  # a slow week lowers the estimate
    assert c["recommended"]["before"]["en"] == f"BDT {rec_before:,.2f}".replace(".00", "")
    assert c["recommended"]["tone"] == "warning" and c["capacity"]["tone"] == "warning"
    assert c["capacity"]["area"]["en"] == "Repayment capacity (P25), week of 28 Dec"
    assert c["recommended"]["value"] == rec_after and c["recommended"]["unit"] == "BDT"
    assert (c["records"]["value"], c["records"]["unit"]) == (len(c["records"]["refs"]), "count")
    for line in c.values():
        assert line["refs"] and line["area"]["bn"] and line["before"]["bn"] and line["after"]["bn"]
    assert all(ref["kind"] == "statement_row" for ref in c["records"]["refs"])


def test_replay_after_a_decision_counts_pressure_weeks(demo):
    client, _ = demo
    assert post(client, APPROVE).status_code == 201
    assert client.get("/borrowers/rina/alerts").json() == []  # the agreed schedule fits the old forecast
    c = lines(client.post("/demo/replay-week"))
    p = c["pressure"]
    assert (p["before"]["en"], p["after"]["en"]) == ("0", "1") and p["tone"] == "critical"
    [alert] = client.get("/borrowers/rina/alerts").json()
    assert alert["type"] == "pressure_week" and [w["weekStart"] for w in alert["weeks"]] == ["2026-12-28"]


def test_replay_twice_is_refused(demo):
    client, _ = demo
    assert client.post("/demo/replay-week").status_code == 200
    r = client.post("/demo/replay-week")
    assert r.status_code == 409 and r.json()["error"]["code"] == "WEEK_ALREADY_ADDED"


def test_replay_without_the_seeded_statement(env, monkeypatch):
    monkeypatch.setenv("DEMO_CONTROLS", "1")
    client, _ = env  # borrowers only, no evidence for Rina
    r = client.post("/demo/replay-week")
    assert r.status_code == 409 and r.json()["error"]["code"] == "DEMO_NOT_SEEDED"


def test_reset_restores_the_seed(demo):
    client, engine = demo
    post(client, APPROVE)
    client.post("/demo/replay-week")
    r = client.post("/demo/reset")
    assert r.status_code == 200 and r.json() == {"borrowers": 8}
    assert len(client.get("/borrowers").json()) == 8
    assert max(t["date"] for t in client.get("/borrowers/rina/transactions").json()) == "2026-12-13"
    with Session(engine) as db:
        assert [d.borrower_id for d in db.scalars(select(Decision))] == ["moriom"]  # only the seeded approval
    assert client.post("/demo/replay-week").status_code == 200  # the week can be replayed again
