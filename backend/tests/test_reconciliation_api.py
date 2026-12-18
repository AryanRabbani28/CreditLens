from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import LedgerEntry, ReconciliationAction
from tests.test_schedule_api import rina


def get(client):
    r = client.get("/borrowers/rina/reconciliation")
    assert r.status_code == 200
    return r.json()


def income_matches(body):
    return [c for c in body["candidates"] if c["digital"]["direction"] == "in"]


def act(client, match_id, action):
    return client.post(f"/reconciliation/{match_id}", json={"action": action})


def test_rina_has_three_pending_candidates_and_a_double_counted_total(env):
    body = get(rina(env))
    assert len(body["candidates"]) == 3
    c = body["candidates"][0]
    assert c["status"] == "pending" and c["decidedAt"] is None
    assert 0 < c["score"] <= 1 and c["reasons"][0]["en"].startswith("Same amount") and c["reasons"][0]["bn"]
    assert c["digital"]["source"]["kind"] == "statement_row" and c["digital"]["provenance"] == "observed"
    assert c["ledger"]["source"]["kind"] == "ledger_entry" and c["ledger"]["provenance"] == "declared"
    assert c["digital"]["amount"] == c["ledger"]["amount"]
    s = body["summary"]
    assert s["confirmedDuplicates"]["value"] == 0
    assert s["reconciledIncome"]["value"] == round(s["digitalIncome"]["value"] + s["ledgerIncome"]["value"], 2)
    assert s["digitalIncome"]["provenance"] == "observed" and s["ledgerIncome"]["provenance"] == "declared"
    assert s["reconciledIncome"]["provenance"] == "inferred"
    for k in ("digitalIncome", "ledgerIncome", "reconciledIncome"):
        assert s[k]["unit"] == "BDT" and s[k]["refs"]


def test_confirm_subtracts_once_and_is_stored_as_an_officer_action(env):
    client = rina(env)
    before = get(client)
    m = income_matches(before)[0]
    r = act(client, m["id"], "confirm")
    assert r.status_code == 200
    after = r.json()
    c = next(x for x in after["candidates"] if x["id"] == m["id"])
    assert c["status"] == "confirmed" and c["decidedBy"] == "officer" and c["decidedAt"]
    s = after["summary"]
    assert s["confirmedDuplicates"]["value"] == m["ledger"]["amount"]
    assert s["confirmedDuplicates"]["refs"] == [m["digital"]["source"], m["ledger"]["source"]]
    assert s["reconciledIncome"]["value"] == round(before["summary"]["reconciledIncome"]["value"] - m["ledger"]["amount"], 2)
    _, engine = env
    with Session(engine) as db:
        assert [a.action for a in db.scalars(select(ReconciliationAction))] == ["confirm"]


def test_reject_then_undo_keeps_history(env):
    client = rina(env)
    m = get(client)["candidates"][0]
    assert act(client, m["id"], "reject").json()["candidates"][0]["status"] == "rejected"
    body = act(client, m["id"], "undo").json()
    assert next(x for x in body["candidates"] if x["id"] == m["id"])["status"] == "pending"
    _, engine = env
    with Session(engine) as db:  # append-only: undo is a new action, nothing is deleted
        assert [a.action for a in db.scalars(select(ReconciliationAction).order_by(ReconciliationAction.at))] == [
            "reject", "undo"]


def test_unknown_match_and_bad_action(env):
    client = rina(env)
    r = act(client, "nope:nope", "confirm")
    assert r.status_code == 404 and r.json()["error"]["code"] == "MATCH_NOT_FOUND"
    m = get(client)["candidates"][0]
    assert act(client, m["id"], "merge").status_code == 422


def test_a_row_cannot_be_confirmed_against_two_entries(env):
    client = rina(env)
    m = get(client)["candidates"][0]
    _, engine = env
    # a second candidate on the same bKash row needs another ledger line with the same amount
    with Session(engine) as db:
        e = db.get(LedgerEntry, m["ledger"]["id"])
        db.add(LedgerEntry(id="twin", photo_id=e.photo_id, n=99, date=e.date, amount_paisa=e.amount_paisa,
                           type=e.type, note=None, marker_x=0.5, marker_y=0.5))
        db.commit()
    assert act(client, m["id"], "confirm").status_code == 200
    r = act(client, f"twin:{m['digital']['id']}", "confirm")
    assert r.status_code == 409 and r.json()["error"]["code"] == "ALREADY_MATCHED"


def test_no_ledger_means_no_candidates(env):
    client, _ = env
    assert client.get("/borrowers/ayesha/reconciliation").json() == {"candidates": [], "summary": None}
    assert client.get("/borrowers/nobody/reconciliation").status_code == 404


def test_withdrawn_consent_stops_reconciliation(env):
    client = rina(env)
    client.delete("/borrowers/rina/consent/ledger")
    r = client.get("/borrowers/rina/reconciliation")
    assert r.status_code == 403 and r.json()["error"]["code"] == "CONSENT_WITHDRAWN"
