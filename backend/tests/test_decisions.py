import pytest

from tests.test_schedule_api import LOAN, rina, rina_after_new_week

APPROVE = {"loan": LOAN, "outcome": "approve", "officer": "Tania A."}
REASON = {"reasonCode": "BORROWER_REQUEST", "reasonText": "Borrower asked for a smaller loan."}
MODIFY = {**APPROVE, "outcome": "modify", "final": {"amount": 15000, "instalment": 1100, "schedule": "fitted"}, **REASON}
DECLINE = {**APPROVE, "outcome": "decline", **REASON}


def post(client, body, borrower="rina"):
    return client.post(f"/borrowers/{borrower}/decisions", json=body)


def code(r):
    return r.json()["error"]["code"]


def test_approve_records_the_server_side_recommendation(env):
    client = rina_after_new_week(env)  # a pressure week, so the fitted schedule is recommended
    r = post(client, APPROVE)
    assert r.status_code == 201
    d = r.json()
    rec = client.get("/borrowers/rina/affordability").json()["recommendedMaxInstalment"]["value"]
    assert d["recommendation"] == {"amount": 20000, "instalment": rec, "schedule": "fitted"}
    assert d["outcome"] == "approve" and d["isOverride"] is False
    assert "final" not in d and "reasonCode" not in d
    assert d["loan"] == LOAN and d["policyVersion"] == "default-1"
    assert d["borrowerId"] == "rina" and d["officer"] == "Tania A." and d["id"] and d["at"]


def test_client_cannot_send_its_own_recommendation(env):
    client = rina(env)
    r = post(client, {**APPROVE, "recommendation": {"amount": 1, "instalment": 1, "schedule": "rigid"}})
    assert r.status_code == 422 and code(r) == "VALIDATION_ERROR"


def above_recommendation(client):
    """A loan whose equal weekly instalment is BDT 100 over Rina's recommended maximum."""
    rec = client.get("/borrowers/rina/affordability").json()["recommendedMaxInstalment"]["value"]
    return {"principal": (int(rec) + 100) * 16, "serviceCharge": 0, "tenorWeeks": 16}


def test_approve_above_the_recommendation_needs_a_reason(env):
    client = rina(env)
    body = {**APPROVE, "loan": above_recommendation(client)}
    for bad in (body, {**body, "reasonCode": "OTHER"}, {**body, "reasonCode": "OTHER", "reasonText": "too short"},
                {**body, "reasonText": "Borrower has a second income."}):
        r = post(client, bad)
        assert r.status_code == 422 and code(r) == "VALIDATION_ERROR" and "Approving above" in r.json()["error"]["message"]
    assert client.get("/decisions/overrides").json() == []
    r = post(client, {**body, **REASON})
    assert r.status_code == 201 and r.json()["isOverride"] is True and r.json()["reasonCode"] == "BORROWER_REQUEST"
    assert client.get("/decisions/overrides").json()[0]["isOverride"] is True


def test_approve_at_or_below_the_recommendation_needs_no_reason(env):
    client = rina(env)
    rec = client.get("/borrowers/rina/affordability").json()["recommendedMaxInstalment"]["value"]
    assert rec >= 1400  # LOAN is 22,400 over 16 weeks
    r = post(client, APPROVE)
    assert r.status_code == 201 and r.json()["isOverride"] is False
    at = {**APPROVE, "loan": {"principal": int(rec) * 16, "serviceCharge": 0, "tenorWeeks": 16}}
    r = post(client, at)
    assert r.status_code == 201 and r.json()["isOverride"] is False


def test_modify_is_an_override_with_final_terms_and_reason(env):
    client = rina(env)
    r = post(client, MODIFY)
    assert r.status_code == 201
    d = r.json()
    assert d["isOverride"] is True and d["final"] == MODIFY["final"]
    assert d["reasonCode"] == "BORROWER_REQUEST" and d["reasonText"] == REASON["reasonText"]


def test_decline_is_an_override_with_reason(env):
    client = rina(env)
    r = post(client, DECLINE)
    assert r.status_code == 201
    assert r.json()["isOverride"] is True and "final" not in r.json()


@pytest.mark.parametrize("body", [
    {k: v for k, v in MODIFY.items() if k != "reasonCode"},  # no reason code
    {k: v for k, v in DECLINE.items() if k != "reasonText"},  # no reason text
    {**MODIFY, "reasonText": "   too short   "},  # under 10 characters once trimmed
    {**DECLINE, "reasonCode": "NOT_A_CODE"},
    {**MODIFY, "reasonText": "x" * 501},
    {k: v for k, v in MODIFY.items() if k != "final"},  # modify without final terms
    {**DECLINE, "final": MODIFY["final"]},  # decline with final terms
    {**APPROVE, "final": MODIFY["final"]},  # approve means the recommendation as it stands
    {**MODIFY, "final": {**MODIFY["final"], "amount": 0}},
    {**MODIFY, "final": {**MODIFY["final"], "schedule": "weekly"}},
    {**APPROVE, "officer": ""},
    {**APPROVE, "outcome": "maybe"},
    {**APPROVE, "loan": {**LOAN, "tenorWeeks": 4}},  # outside the lender policy tenor range
])
def test_invalid_decisions_are_refused(env, body):
    client = rina(env)
    r = post(client, body)
    assert r.status_code == 422 and code(r) == "VALIDATION_ERROR"
    assert client.get("/decisions/overrides").json() == []


def test_without_evidence_only_the_officers_own_call_is_recorded(env):
    client, _ = env
    r = post(client, APPROVE, borrower="ayesha")
    assert r.status_code == 422 and code(r) == "INSUFFICIENT_EVIDENCE"
    r = post(client, DECLINE, borrower="ayesha")
    assert r.status_code == 201
    assert "recommendation" not in r.json() and r.json()["isOverride"] is True  # no estimate, so no recommendation


def test_override_log_lists_every_decision_newest_first(env):
    client = rina(env)
    ids = [post(client, b).json()["id"] for b in (APPROVE, MODIFY, DECLINE)]
    log = client.get("/decisions/overrides")
    assert log.status_code == 200
    rows = log.json()
    assert [d["id"] for d in rows] == ids[::-1]
    assert [d["isOverride"] for d in rows] == [True, True, False]


def test_decisions_are_append_only(env):
    client = rina(env)
    d = post(client, APPROVE).json()
    assert client.delete(f"/decisions/{d['id']}").status_code in (404, 405)
    assert client.put(f"/borrowers/rina/decisions/{d['id']}", json=MODIFY).status_code in (404, 405)


def test_unknown_borrower(env):
    client, _ = env
    r = post(client, DECLINE, borrower="nobody")
    assert r.status_code == 404 and code(r) == "BORROWER_NOT_FOUND"
