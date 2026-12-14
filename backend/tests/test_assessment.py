from pathlib import Path

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Document, Transaction

FIX = Path(__file__).parent / "fixtures"
MORIOM = (FIX / "synthetic_statement_moriom_16w.pdf").read_bytes()
PW = "01000000002"
INSUFFICIENT = "Insufficient evidence to estimate repayment capacity."
WITHDRAWN = "Statement consent was withdrawn"
WITHDRAWN = "Statement consent was withdrawn"
KEYS = ["income", "business", "household", "instalments", "buffer", "remaining", "cap", "recommended"]
HH = {"kind": "household_expense", "amount": 3000, "frequency": "weekly", "declaredBy": "officer"}
BIZ = {**HH, "kind": "business_expense", "amount": 1000}  # moriom's observed business spending is outside the last 8 weeks


def load_moriom(client):
    client.post("/borrowers/moriom/consent", json={"scope": "statements", "givenBy": "officer"})
    r = client.post("/borrowers/moriom/documents", files={"file": ("s.pdf", MORIOM, "application/pdf")},
                    data={"password": PW})
    assert r.status_code == 201


def test_forecast_and_affordability_end_to_end(env):
    client, _ = env
    load_moriom(client)
    client.post("/borrowers/moriom/declarations", json=HH)
    client.post("/borrowers/moriom/declarations", json=BIZ)

    f = client.get("/borrowers/moriom/forecast")
    assert f.status_code == 200
    fb = f.json()
    assert fb["model"] == {"id": "residual_quantile", "version": "0.1"}
    assert fb["historyWeeks"] == len(fb["history"]) >= 8
    assert all(h["provenance"] == "observed" and isinstance(h["value"], float | int) for h in fb["history"])
    assert [p["horizon"] for p in fb["points"]] == list(range(1, 13))
    assert all(p["provenance"] == "forecast" for p in fb["points"])
    p = fb["points"][0]
    assert set(p) == {"weekStart", "horizon", "p25", "p50", "p75", "baseline", "baselineSeasonal", "zone", "band", "provenance"}
    assert p["p25"] <= p["p50"] <= p["p75"] and p["zone"] == "actionable"
    assert fb["points"][4]["zone"] == "higher_uncertainty"

    a = client.get("/borrowers/moriom/affordability")
    assert a.status_code == 200
    ab = a.json()
    assert ab["status"] == "ok" and ab["policyVersion"] == "default-1"
    steps = {s["key"]: s for s in ab["steps"]}
    assert [k for k in steps if k not in ("other_income", "remittances")] == KEYS
    for s in ab["steps"]:
        v = s["value"]
        assert v["provenance"] in {"observed", "declared", "inferred", "forecast"} and v["refs"] and v["unit"] == "BDT"
    assert steps["income"]["value"]["provenance"] == "forecast"
    rec = ab["recommendedMaxInstalment"]
    assert rec == steps["recommended"]["value"]
    assert 0 <= rec["value"] <= steps["cap"]["value"]["value"]
    assert steps["household"]["value"]["value"] <= -3000  # taka, negative step, at least the declaration
    assert steps["income"]["value"]["value"] == pytest.approx(
        sum(p["p25"] for p in fb["points"][:4]) / 4, abs=0.01)
    [line] = ab["instalmentLines"]  # no declared obligation, so the observed lender payments count
    assert line["lender"] == "Observed lender payments" and line["provenance"] == "observed"
    assert steps["instalments"]["value"]["value"] == -line["weeklyAmount"]
    assert "weeklyAmount" not in repr(ab["steps"])


def test_affordability_missing_household_declaration(env):
    client, _ = env
    load_moriom(client)
    r = client.get("/borrowers/moriom/affordability")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "insufficient_evidence" and body["message"] == INSUFFICIENT
    assert "No household expense declaration" in body["missing"] and body["policyVersion"] == "default-1"
    assert "steps" not in body and "Fewer than 8 weeks of records" not in body["missing"]


def test_no_documents(env):
    client, _ = env
    client.post("/borrowers/rina/declarations", json=HH)
    a = client.get("/borrowers/rina/affordability")
    assert a.status_code == 200
    assert a.json()["status"] == "insufficient_evidence" and a.json()["message"] == INSUFFICIENT
    assert "Fewer than 8 weeks of records" in a.json()["missing"]
    f = client.get("/borrowers/rina/forecast")
    assert f.status_code == 422
    assert f.json() == {"error": {"code": "INSUFFICIENT_EVIDENCE", "message": INSUFFICIENT,
                                  "details": {"missing": ["Fewer than 8 weeks of records"]}}}


def test_policy_version_used_and_declared_obligation(env):
    client, _ = env
    load_moriom(client)
    client.post("/borrowers/moriom/declarations", json=HH)
    client.post("/borrowers/moriom/declarations", json=BIZ)
    client.post("/borrowers/moriom/declarations", json={
        "kind": "obligation", "amount": 700, "frequency": "weekly", "lender": "ASA", "declaredBy": "borrower"})
    client.put("/policy", json={"bufferPct": 0.1, "capPct": 0.5, "capAbs": None, "minInstalment": 100,
                                "maxInstalment": 5000, "maxWeeklyShift": 500, "tenorMinWeeks": 12, "tenorMaxWeeks": 52})
    ab = client.get("/borrowers/moriom/affordability").json()
    assert ab["policyVersion"] == "v1"
    [line] = ab["instalmentLines"]
    assert line == {"lender": "ASA", "weeklyAmount": 700, "provenance": "declared", "excluded": False}
    steps = {s["key"]: s for s in ab["steps"]}
    assert steps["instalments"]["value"]["value"] == -700


@pytest.mark.parametrize("path", ["forecast", "affordability"])
def test_unknown_borrower(env, path):
    client, _ = env
    r = client.get(f"/borrowers/nobody/{path}")
    assert r.status_code == 404 and r.json()["error"]["code"] == "BORROWER_NOT_FOUND"


def test_withdrawn_statement_consent_stops_processing_but_keeps_data(env):
    client, engine = env
    load_moriom(client)
    client.post("/borrowers/moriom/declarations", json=HH)
    client.post("/borrowers/moriom/declarations", json=BIZ)
    assert client.get("/borrowers/moriom/affordability").json()["status"] == "ok"

    def tx_count():
        with Session(engine) as s:
            return s.scalar(select(func.count()).select_from(Transaction)
                            .join(Document, Transaction.document_id == Document.id)
                            .where(Document.borrower_id == "moriom"))

    before = tx_count()
    assert before > 0
    assert client.delete("/borrowers/moriom/consent/statements").status_code == 204

    f = client.get("/borrowers/moriom/forecast")
    assert f.status_code == 422
    assert f.json() == {"error": {"code": "INSUFFICIENT_EVIDENCE", "message": INSUFFICIENT,
                                  "details": {"missing": [WITHDRAWN]}}}
    a = client.get("/borrowers/moriom/affordability").json()
    assert a["status"] == "insufficient_evidence" and a["message"] == INSUFFICIENT
    assert a["missing"][0] == WITHDRAWN
    assert tx_count() == before

    client.post("/borrowers/moriom/consent", json={"scope": "statements", "givenBy": "officer"})
    assert client.get("/borrowers/moriom/forecast").status_code == 200
    assert client.get("/borrowers/moriom/affordability").json()["status"] == "ok"


def test_no_documents_has_no_consent_reason(env):
    client, _ = env
    client.post("/borrowers/rina/declarations", json=HH)
    assert WITHDRAWN not in client.get("/borrowers/rina/affordability").json()["missing"]
    assert WITHDRAWN not in client.get("/borrowers/rina/forecast").json()["error"]["details"]["missing"]
