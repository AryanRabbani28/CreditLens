from datetime import date

import pytest
from sqlalchemy.orm import Session

from app.demo_data import add_new_week
from seed import seed_rina_evidence
from tests.test_assessment import INSUFFICIENT, load_moriom

TODAY = date(2026, 12, 21)  # a Monday, as in conftest
LOAN = {"principal": 20000, "serviceCharge": 2400, "tenorWeeks": 16}
NO_SCHEDULE = "No schedule within lender limits avoids pressure weeks. Consider reviewing loan size or tenor."


def rina(env):
    client, engine = env
    with Session(engine) as s:
        seed_rina_evidence(s, TODAY)
        s.commit()
    return client


def rina_after_new_week(env):
    """Rina once the prepared slow week is in: next week's capacity dips, so the schedule has something to fit."""
    client = rina(env)
    with Session(env[1]) as s:
        add_new_week(s)
    return client


def amounts(option):
    return [w["instalment"] for w in option["weeks"]]


def test_schedule_keeps_totals_and_uses_weekly_capacity(env):
    client = rina(env)
    r = client.get("/borrowers/rina/schedule", params=LOAN)
    assert r.status_code == 200
    s = r.json()
    rigid, fitted = s["rigid"], s["fitted"]
    totals = {"principal": 20000, "serviceCharge": 2400, "totalRepayment": 22400, "maturity": "2027-04-12"}
    assert rigid["totals"] == fitted["totals"] == totals
    assert sum(amounts(rigid)) == pytest.approx(22400) and sum(amounts(fitted)) == pytest.approx(22400)
    assert amounts(rigid) == [1400] * 16
    assert rigid["weeks"][0]["weekStart"] == "2026-12-28"  # the Monday after today
    assert all(date.fromisoformat(w["weekStart"]).weekday() == 0 for w in rigid["weeks"])
    for r_, f in zip(amounts(rigid), amounts(fitted)):
        assert abs(f - r_) <= 500 and 100 <= f <= 5000  # default policy: max shift, min and max instalment
    assert s["policyVersion"] == "default-1"

    # weekly capacity = that week's P25 business income minus the same deductions affordability uses
    p25 = {p["weekStart"]: p["p25"] for p in client.get("/borrowers/rina/forecast").json()["points"]}
    steps = {x["key"]: x["value"]["value"] for x in client.get("/borrowers/rina/affordability").json()["steps"]}
    deductions = steps["income"] - steps["remaining"]
    overlap = [w for w in rigid["weeks"] if w["weekStart"] in p25]
    assert len(overlap) >= 4
    for w in overlap:
        assert w["capacityP25"] == pytest.approx(p25[w["weekStart"]] - deductions, abs=0.01)
        assert w["pressure"] == (w["instalment"] > w["capacityP25"])


def test_feasible_loan_removes_pressure_weeks(env):
    client = rina_after_new_week(env)
    s = client.get("/borrowers/rina/schedule", params={"principal": 13000, "serviceCharge": 1300,
                                                       "tenorWeeks": 16}).json()
    assert s["rigid"]["pressureWeeks"] >= 1
    assert s["fitted"]["pressureWeeks"] == 0
    assert s["feasible"] is True and "message" not in s


def test_pressure_that_cannot_be_avoided_says_so(env):
    client = rina_after_new_week(env)
    s = client.get("/borrowers/rina/schedule", params=LOAN).json()
    assert s["feasible"] is False and s["message"] == NO_SCHEDULE
    assert 1 <= s["fitted"]["pressureWeeks"] <= s["rigid"]["pressureWeeks"]
    first = s["fitted"]["weeks"][0]
    assert first["pressure"] and first["instalment"] == 900  # lowered by the full BDT 500 shift


def test_equal_instalment_above_lender_maximum(env):
    client = rina(env)
    s = client.get("/borrowers/rina/schedule", params=LOAN | {"principal": 100000}).json()  # 6,400 a week
    assert s["feasible"] is False and "fitted" not in s and s["message"] == NO_SCHEDULE
    assert "Each instalment is at most BDT 5,000.00" in s["constraints"]


def test_insufficient_evidence(env):
    client, _ = env
    r = client.get("/borrowers/ayesha/schedule", params=LOAN)
    assert r.status_code == 422
    err = r.json()["error"]
    assert err["code"] == "INSUFFICIENT_EVIDENCE" and err["message"] == INSUFFICIENT and err["details"]["missing"]


@pytest.mark.parametrize("bad", [
    {"tenorWeeks": 4},  # below the policy minimum of 12
    {"tenorWeeks": 60},  # above the policy maximum of 52
    {"principal": 0},
    {"serviceCharge": -1},
])
def test_invalid_loan_terms(env, bad):
    client, _ = env
    load_moriom(client)
    r = client.get("/borrowers/moriom/schedule", params=LOAN | bad)
    assert r.status_code == 422 and r.json()["error"]["code"] == "VALIDATION_ERROR"


def test_missing_loan_terms(env):
    client, _ = env
    r = client.get("/borrowers/moriom/schedule", params={"principal": 20000})
    assert r.status_code == 422 and r.json()["error"]["code"] == "VALIDATION_ERROR"


def test_unknown_borrower(env):
    client, _ = env
    r = client.get("/borrowers/nobody/schedule", params=LOAN)
    assert r.status_code == 404 and r.json()["error"]["code"] == "BORROWER_NOT_FOUND"
