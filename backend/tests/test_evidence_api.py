from datetime import date, timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import StatementPage, Transaction, TransactionCorrection
from seed import seed_rina_evidence

WITHDRAWN = {"error": {"code": "CONSENT_WITHDRAWN", "message": "Statement consent was withdrawn.", "details": {}}}


@pytest.fixture
def env(env):
    """The shared env plus Rina's synthetic statement, consent and declarations; Ayesha has none."""
    client, engine = env
    with Session(engine) as s:
        seed_rina_evidence(s, date(2026, 12, 21))
    return client, engine


def rina_txs(client):
    r = client.get("/borrowers/rina/transactions")
    assert r.status_code == 200
    return r.json()


def business_income_row(client):
    """A business_income row of rina that falls in a complete week of the forecast history."""
    history = {h["weekStart"]: h["value"] for h in client.get("/borrowers/rina/forecast").json()["history"]}
    for t in rina_txs(client):
        d = date.fromisoformat(t["date"])
        ws = (d - timedelta(days=d.weekday())).isoformat()
        if t["category"] == "business_income" and t["direction"] == "in" and ws in history:
            return t, ws, history[ws]
    raise AssertionError("no business_income row")


def test_transactions_rina_and_ayesha(env):
    client, _ = env
    txs = rina_txs(client)
    assert txs
    keys = [(t["date"], t["source"]["documentId"], t["source"]["page"], t["source"]["rowIndex"]) for t in txs]
    assert keys == sorted(keys)
    for t in txs:
        assert t["source"]["kind"] == "statement_row" and len(t["source"]["bbox"]) == 4
        assert t["corrections"] == [] and t["provenance"] == "observed" and isinstance(t["flags"], list)
        assert t["direction"] in ("in", "out") and t["amount"] > 0
    assert client.get("/borrowers/ayesha/transactions").json() == []


def test_patch_recategorises_and_keeps_original(env):
    client, engine = env
    t = rina_txs(client)[0]
    new = "other" if t["category"] != "other" else "cash_in"
    r = client.patch(f"/transactions/{t['id']}", json={"category": new, "note": "checked with borrower"})
    assert r.status_code == 200
    body = r.json()
    assert body["category"] == new and body["id"] == t["id"]
    [c] = body["corrections"]
    assert (c["from"], c["to"], c["by"], c["note"]) == (t["category"], new, "officer", "checked with borrower")
    assert c["at"]
    with Session(engine) as s:
        assert s.get(Transaction, t["id"]).category == t["category"]  # the original is never overwritten
    # same category again: unchanged, no new row
    again = client.patch(f"/transactions/{t['id']}", json={"category": new})
    assert again.status_code == 200 and again.json() == body
    with Session(engine) as s:
        assert len(s.scalars(select(TransactionCorrection)).all()) == 1
    # a further change chains from the effective category
    back = client.patch(f"/transactions/{t['id']}", json={"category": t["category"]}).json()
    assert [(c["from"], c["to"]) for c in back["corrections"]] == [(t["category"], new), (new, t["category"])]
    assert "note" not in back["corrections"][1]
    assert rina_txs(client)[0]["corrections"] == back["corrections"]


def test_patch_errors(env):
    client, _ = env
    t = rina_txs(client)[0]
    r = client.patch(f"/transactions/{t['id']}", json={"category": "risk_score"})
    assert r.status_code == 422 and r.json()["error"]["code"] == "VALIDATION_ERROR"
    r = client.patch("/transactions/nope", json={"category": "other"})
    assert r.status_code == 404 and r.json()["error"]["code"] == "TRANSACTION_NOT_FOUND"


def test_correction_changes_the_assessment(env):
    client, _ = env
    t, ws, before = business_income_row(client)
    assert client.patch(f"/transactions/{t['id']}", json={"category": "transfer_in"}).status_code == 200
    after = {h["weekStart"]: h["value"] for h in client.get("/borrowers/rina/forecast").json()["history"]}[ws]
    assert after == pytest.approx(before - t["amount"])


def first_page(client):
    doc = rina_txs(client)[0]["source"]
    return doc["documentId"], doc["page"]


def test_page_and_image(env):
    client, engine = env
    doc, page = first_page(client)
    r = client.get(f"/documents/{doc}/pages/{page}")
    assert r.status_code == 200
    body = r.json()
    assert body["documentId"] == doc and body["page"] == page
    assert body["imageUrl"] == f"/documents/{doc}/pages/{page}/image"
    assert body["widthPt"] > 0 and body["heightPt"] > 0 and isinstance(body["piiBoxes"], list)
    with Session(engine) as s:
        sp = s.get(StatementPage, (doc, page))
        raw, masked = sp.png_raw, sp.png_masked
    img = client.get(body["imageUrl"])
    assert img.status_code == 200 and img.headers["content-type"] == "image/png"
    assert img.headers["cache-control"] == "no-store"
    assert img.content == masked and img.content.startswith(b"\x89PNG")
    assert client.get(body["imageUrl"], params={"masked": "true"}).content == masked
    assert client.get(body["imageUrl"], params={"masked": "false"}).content == raw
    r = client.get(f"/documents/{doc}/pages/999")
    assert r.status_code == 404 and r.json()["error"]["code"] == "PAGE_NOT_FOUND"
    assert client.get(f"/documents/{doc}/pages/999/image").json()["error"]["code"] == "PAGE_NOT_FOUND"
    assert client.get("/documents/nope/pages/1").json()["error"]["code"] == "PAGE_NOT_FOUND"


def test_missing_image_bytes_never_fall_back_to_raw(env):
    client, engine = env
    doc, page = first_page(client)
    with Session(engine) as s:
        s.get(StatementPage, (doc, page)).png_masked = None
        s.commit()
    r = client.get(f"/documents/{doc}/pages/{page}/image")
    assert r.status_code == 404 and r.json()["error"]["code"] == "PAGE_IMAGE_NOT_FOUND"


def test_evidence_map(env):
    client, _ = env
    r = client.get("/borrowers/rina/evidence-map")
    assert r.status_code == 200
    em = r.json()
    assert em["weeksOfRecords"] >= 8 and len(em["weekly"]) == em["weeksOfRecords"]
    assert all(isinstance(w["lean"], bool) for w in em["weekly"])
    assert em["leanThreshold"] is not None and em["dateFrom"] and em["dateTo"]
    w = em["weekly"][0]
    assert w["net"]["value"] == pytest.approx(w["inflow"]["value"] - w["outflow"]["value"])
    assert w["inflow"]["provenance"] == "observed" and w["inflow"]["unit"] == "BDT"
    avg = em["summary"]["avgWeeklyIncome"]
    assert avg["refs"] and avg["unit"] == "BDT"
    assert em["summary"]["leanWeeks"]["unit"] == "weeks"
    assert set(em["coverage"]) == {"observed", "declared"}
    assert em["monthly"] == [] or em["monthly"][0]["monthStart"].endswith("-01")

    empty = client.get("/borrowers/ayesha/evidence-map")
    assert empty.status_code == 200
    e = empty.json()
    assert e["weeksOfRecords"] == 0 and e["weekly"] == [] and e["leanThreshold"] is None
    assert e["summary"] == {"avgWeeklyIncome": None, "volatility": None, "leanWeeks": None, "obligations": None}
    assert e["coverage"] is None


def test_withdrawn_consent_blocks_everything(env):
    client, _ = env
    t = rina_txs(client)[0]
    doc, page = first_page(client)
    assert client.delete("/borrowers/rina/consent/statements").status_code == 204
    for r in (
        client.get("/borrowers/rina/transactions"),
        client.patch(f"/transactions/{t['id']}", json={"category": "other"}),
        client.get("/borrowers/rina/evidence-map"),
        client.get(f"/documents/{doc}/pages/{page}"),
        client.get(f"/documents/{doc}/pages/{page}/image"),
        client.get(f"/documents/{doc}/pages/{page}/image", params={"masked": "false"}),
    ):
        assert r.status_code == 403 and r.json() == WITHDRAWN


@pytest.mark.parametrize("path", ["transactions", "evidence-map"])
def test_unknown_borrower(env, path):
    client, _ = env
    r = client.get(f"/borrowers/nobody/{path}")
    assert r.status_code == 404 and r.json()["error"]["code"] == "BORROWER_NOT_FOUND"
