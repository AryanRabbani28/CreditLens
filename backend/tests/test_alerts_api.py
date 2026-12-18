from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import dhaka_today
from app.main import app
from app.models import PlannedInstalment
from tests.test_decisions import APPROVE, DECLINE, MODIFY, post
from tests.test_schedule_api import LOAN, rina


def alerts(client, borrower="rina"):
    r = client.get(f"/borrowers/{borrower}/alerts")
    assert r.status_code == 200
    return r.json()


def test_no_decision_means_no_planned_instalment_and_no_alert(env):
    assert alerts(rina(env)) == []  # the seeded statement is fresh, and nothing has been decided


def test_modify_above_capacity_raises_a_pressure_alert_for_the_window(env):
    client = rina(env)
    assert post(client, {**MODIFY, "final": {"amount": 15000, "instalment": 50000, "schedule": "rigid"}}).status_code == 201
    [a] = alerts(client)
    assert a["type"] == "pressure_week" and a["id"] == "pressure_week:2026-12-21" and a["triggeredAt"] == "2026-12-21"
    # today is Monday 21 Dec; the first instalment is the Monday after, so 3 instalments fall in the next 4 weeks
    assert [w["weekStart"] for w in a["weeks"]] == ["2026-12-28", "2027-01-04", "2027-01-11"]
    assert all(w["instalment"] == 50000 and w["capacityP25"] < 50000 for w in a["weeks"])
    assert a["message"]["en"].startswith("In 3 of the next 4 weeks the planned instalment (BDT 50,000)")
    assert a["message"]["bn"] and a["rule"]["bn"] and len(a["facts"]) == 3
    kinds = [r["kind"] for r in a["refs"]]
    assert kinds[0] == "model" and "statement_row" in kinds  # the forecast, and the income rows behind it


def test_small_instalment_or_decline_raises_nothing(env):
    client = rina(env)
    post(client, {**MODIFY, "final": {"amount": 5000, "instalment": 1, "schedule": "rigid"}})
    assert alerts(client) == []
    post(client, DECLINE)  # the latest decision counts: nothing is planned after a decline
    assert alerts(client) == []


def test_approve_stores_the_agreed_schedule_and_alerts_on_its_pressure_weeks(env):
    client = rina(env)
    d = post(client, APPROVE).json()
    sched = client.get("/borrowers/rina/schedule", params=LOAN).json()
    agreed = sched[d["recommendation"]["schedule"]]["weeks"]
    _, engine = env
    with Session(engine) as db:
        stored = db.scalars(select(PlannedInstalment).where(PlannedInstalment.decision_id == d["id"])
                            .order_by(PlannedInstalment.week_start)).all()
    assert [(p.week_start.isoformat(), p.instalment_paisa / 100) for p in stored] == [
        (w["weekStart"], w["instalment"]) for w in agreed]
    expected = [w["weekStart"] for w in agreed[:3] if w["pressure"]]
    got = alerts(client)
    assert [w["weekStart"] for a in got for w in a["weeks"]] == expected


def test_stale_records_alert(env):
    client = rina(env)
    app.dependency_overrides[dhaka_today] = lambda: date(2027, 1, 20)
    [a] = alerts(client)
    assert a["type"] == "stale_records" and a["refs"][0]["kind"] == "statement_row"
    assert a["message"]["en"].startswith("Records last updated 38 days ago")  # newest row 13 Dec


def test_no_statement_no_alerts_unknown_borrower_and_withdrawn_consent(env):
    client = rina(env)
    assert alerts(client, "ayesha") == []
    assert client.get("/borrowers/nobody/alerts").status_code == 404
    client.delete("/borrowers/rina/consent/statements")
    r = client.get("/borrowers/rina/alerts")
    assert r.status_code == 403 and r.json()["error"]["code"] == "CONSENT_WITHDRAWN"
