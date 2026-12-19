import copy
import json
import re

import pytest

from app import gemini
from app.engine.ask import DECLINE_TEXT
from app.routers import ask as ask_router
from tests.test_schedule_api import LOAN, rina

REQ = {"question": "Can Rina afford a bigger loan?", "lang": "en", "loan": LOAN}
F0 = "Loan under assessment: principal BDT 20,000, service charge BDT 2,400, 16 weeks"


@pytest.fixture(autouse=True)
def _reset_rate_limit():
    ask_router._asks.clear()


def call(name, args, cid="c1"):
    part = {"functionCall": {"name": name, "args": args, "id": cid}, "thoughtSignature": "sig"}
    return {"candidates": [{"content": {"role": "model", "parts": [part]}}],
            "usageMetadata": {"totalTokenCount": 10}}


def say(obj=None):
    text = "ok" if obj is None else json.dumps(obj)
    return {"candidates": [{"content": {"role": "model", "parts": [{"text": text}]}}],
            "usageMetadata": {"totalTokenCount": 7}}


def answer(*sentences, declared=False, reason="none"):
    return say({"declined": declared, "decline_reason": reason,
                "sentences": [{"text": t, "fact_ids": ids} for t, ids in sentences]})


class Fake:
    """Scripted stand-in for gemini.generate: returns each response in turn and records the request bodies."""

    def __init__(self, *responses):
        self.responses, self.bodies = list(responses), []

    def __call__(self, body):
        self.bodies.append(copy.deepcopy(body))
        r = self.responses.pop(0)
        if isinstance(r, Exception):
            raise r
        return r, 5


def ask(client, fake, monkeypatch, **over):
    monkeypatch.setattr(gemini, "generate", fake)
    return client.post("/borrowers/rina/ask", json={**REQ, **over})


def test_tool_call_then_cited_answer_is_verified(env, monkeypatch):
    fake = Fake(call("try_loan_terms", {"principal_taka": 30000, "tenor_weeks": 46}),
                answer(("The loan under assessment is BDT 20,000 over 16 weeks.", ["f0"])))
    r = ask(rina(env), fake, monkeypatch)
    assert r.status_code == 200
    a = r.json()
    assert a["status"] == "verified" and a["source"] == "live" and a["lang"] == "en"
    assert a["sentences"] == [{"text": "The loan under assessment is BDT 20,000 over 16 weeks.", "factIds": ["f0"]}]
    assert a["facts"][0] == {"id": "f0", "text": {"en": F0, "bn": a["facts"][0]["text"]["bn"]}}
    [tc] = a["toolCalls"]
    assert tc["name"] == "try_loan_terms" and tc["factIds"][0] == "f1"
    assert tc["label"]["en"] == "Tried loan terms: principal BDT 30,000, 46 weeks"
    terms = next(f for f in a["facts"] if f["id"] == "f1")["text"]["en"]
    assert terms.startswith("Terms tried: principal BDT 30,000, service charge BDT 3,600 (assumed at the same rate")
    assert a["checks"] == {"sentences": 1, "verified": 1}
    assert a["latencyMs"] == 10 and a["tokens"] == 17 and a["model"] and a["answeredAt"]
    assert "reason" not in a and "declineReason" not in a
    # one tool round (MAX_ROUNDS = 1), then a fresh final call that carries every engine fact
    first, final = fake.bodies
    assert "tools" in first and "tools" not in final
    assert final["generationConfig"]["responseMimeType"] == "application/json"
    assert "f1: Terms tried" in final["contents"][0]["parts"][0]["text"]


def test_get_assessment_tool_returns_engine_facts(env, monkeypatch):
    fake = Fake(call("get_assessment", {}), say(), answer(("x BDT 20,000", ["f0"])))
    a = ask(rina(env), fake, monkeypatch).json()
    assert a["toolCalls"][0]["label"]["en"] == "Checked the assessment"
    assert any(f["text"]["en"].startswith("Recommended maximum instalment: BDT") for f in a["facts"])


def test_get_alerts_tool_with_no_alerts(env, monkeypatch):
    a = ask(rina(env), Fake(call("get_alerts", {}), answer(("None.", ["f1"]))), monkeypatch).json()
    assert a["toolCalls"][0]["label"]["en"] == "Checked alerts"
    assert a["facts"][1]["text"]["en"] == "No open alerts" and a["status"] == "verified"


def test_unknown_tool_is_skipped(env, monkeypatch):
    a = ask(rina(env), Fake(call("drop_tables", {}), say(), answer(("Loan BDT 20,000.", ["f0"]))), monkeypatch).json()
    assert a["toolCalls"] == [] and len(a["facts"]) == 1


def test_number_not_in_facts_is_unverified(env, monkeypatch):
    fake = Fake(say(), answer(("The instalment is BDT 99,999.", ["f0"])))
    a = ask(rina(env), fake, monkeypatch).json()
    assert a["status"] == "unverified" and a["reason"] == "UNKNOWN_NUMBER" and a["sentences"] == []
    assert a["checks"] == {"sentences": 1, "verified": 0} and a["facts"][0]["id"] == "f0"


def test_unverified_answers_are_not_stored(env, monkeypatch):
    client = rina(env)
    ask(client, Fake(say(), answer(("The instalment is BDT 99,999.", ["f0"]))), monkeypatch)
    r = ask(client, Fake(gemini.AiUnavailable()), monkeypatch)
    assert r.status_code == 503


def test_bad_json_is_no_answer(env, monkeypatch):
    a = ask(rina(env), Fake(say(), say()), monkeypatch).json()  # final reply is the text "ok", not JSON
    assert a["status"] == "unverified" and a["reason"] == "NO_ANSWER"


def test_declined_decision_returns_fixed_text(env, monkeypatch):
    fake = Fake(say(), answer(("You should approve it.", ["f0"]), declared=True, reason="decision"))
    a = ask(rina(env), fake, monkeypatch, lang="bn").json()
    assert a["status"] == "declined" and a["declineReason"] == "decision" and a["lang"] == "bn"
    assert a["sentences"] == [{"text": DECLINE_TEXT["decision"]["bn"], "factIds": ["f0"]}]
    assert a["checks"] == {"sentences": 1, "verified": 1}


def test_declined_out_of_scope(env, monkeypatch):
    a = ask(rina(env), Fake(say(), answer(declared=True, reason="out_of_scope")), monkeypatch).json()
    assert a["declineReason"] == "out_of_scope" and a["sentences"][0]["text"] == DECLINE_TEXT["out_of_scope"]["en"]


def test_saved_answer_served_when_gemini_fails(env, monkeypatch):
    client = rina(env)
    live = ask(client, Fake(say(), answer(("Loan BDT 20,000.", ["f0"]))), monkeypatch).json()
    r = ask(client, Fake(gemini.AiUnavailable()), monkeypatch, question="  can RINA afford   a bigger loan? ")
    assert r.status_code == 200
    saved = r.json()
    assert saved["source"] == "saved" and saved["sentences"] == live["sentences"]
    assert saved["answeredAt"] == live["answeredAt"]
    # a different language or loan has its own key
    assert ask(client, Fake(gemini.AiUnavailable()), monkeypatch, lang="bn").status_code == 503


def test_503_when_gemini_fails_and_nothing_stored(env, monkeypatch):
    r = ask(rina(env), Fake(gemini.AiUnavailable()), monkeypatch)
    assert r.status_code == 503
    assert r.json()["error"] == {"code": "AI_UNAVAILABLE", "message": "The AI service is not available right now.",
                                 "details": {}}


def test_phone_number_is_masked_before_gemini(env, monkeypatch):
    fake = Fake(say(), answer(("Loan BDT 20,000.", ["f0"])))
    ask(rina(env), fake, monkeypatch, question="Call 01712345678 about the loan")
    sent = json.dumps(fake.bodies)
    assert "01712345678" not in sent and "017******78" in fake.bodies[0]["contents"][0]["parts"][0]["text"]


def test_borrower_name_is_masked_before_gemini(env, monkeypatch):
    fake = Fake(say(), answer(("Loan BDT 20,000.", ["f0"])))
    client = rina(env)
    name = client.get("/borrowers/rina").json()["name"]
    ask(client, fake, monkeypatch, question=f"Can {name} afford 30,000?")
    sent = json.dumps(fake.bodies, ensure_ascii=False)
    assert not any(re.search(rf"\b{w}\b", sent, re.IGNORECASE) for w in name.split() if len(w) > 1)


def test_out_of_range_tenor_fact_is_bangla(env, monkeypatch):
    fake = Fake(call("try_loan_terms", {"principal_taka": 30000, "tenor_weeks": 3}), say(),
                answer(("x BDT 20,000", ["f0"])))
    a = ask(rina(env), fake, monkeypatch, lang="bn").json()
    fact = next(f for f in a["facts"] if f["id"] == "f1")["text"]
    assert fact["en"].startswith("Tenor must be") and not re.search("[A-Za-z]", fact["bn"])


def test_rate_limit_falls_back_without_calling_gemini(env, monkeypatch):
    client = rina(env)
    for _ in range(ask_router.ASKS_PER_MINUTE):
        assert ask(client, Fake(say(), answer(("Loan BDT 20,000.", ["f0"]))), monkeypatch).status_code == 200
    fake = Fake()
    monkeypatch.setattr(gemini, "generate", fake)
    assert client.post("/borrowers/rina/ask", json=REQ).json()["source"] == "saved"  # same question was stored
    assert client.post("/borrowers/rina/ask", json={**REQ, "question": "A new one?"}).status_code == 503
    assert fake.bodies == []


def test_unknown_borrower_is_404(env, monkeypatch):
    monkeypatch.setattr(gemini, "generate", lambda body: pytest.fail("Gemini must not be called"))
    r = env[0].post("/borrowers/nobody/ask", json=REQ)
    assert r.status_code == 404 and r.json()["error"]["code"] == "BORROWER_NOT_FOUND"


@pytest.mark.parametrize("question", ["", "   ", "x" * 301])
def test_question_length_is_validated(env, monkeypatch, question):
    monkeypatch.setattr(gemini, "generate", lambda body: pytest.fail("Gemini must not be called"))
    r = env[0].post("/borrowers/rina/ask", json={**REQ, "question": question})
    assert r.status_code == 422 and r.json()["error"]["code"] == "VALIDATION_ERROR"


@pytest.mark.parametrize("loan", [{**LOAN, "principal": 0}, {**LOAN, "serviceCharge": -1}, {**LOAN, "tenorWeeks": 0},
                                  {**LOAN, "principal": 100.123}])
def test_loan_is_validated(env, loan):
    assert env[0].post("/borrowers/rina/ask", json={**REQ, "loan": loan}).status_code == 422


def test_no_key_means_ai_unavailable(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(gemini.AiUnavailable):
        gemini.generate({"contents": []})


class _Resp:
    def __init__(self, status, body):
        self.status_code, self._body = status, body

    def json(self):
        return self._body


def test_generate_sends_the_key_in_a_header_and_reads_tokens(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    seen = {}

    def post(url, **kw):
        seen.update(url=url, **kw)
        return _Resp(200, {"candidates": [{"content": {"parts": []}}]})

    monkeypatch.setattr(gemini.httpx2, "post", post)
    body, ms = gemini.generate({"contents": []})
    assert body["candidates"] and ms >= 0
    assert "test-key" not in seen["url"] and seen["headers"]["x-goog-api-key"] == "test-key"
    assert seen["url"].endswith(f"/models/{gemini.model_name()}:generateContent") and seen["timeout"] == 30


@pytest.mark.parametrize("resp", [_Resp(500, {}), _Resp(200, {"candidates": []}), _Resp(200, {})])
def test_generate_failures_raise_ai_unavailable(monkeypatch, resp):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(gemini.httpx2, "post", lambda url, **kw: resp)
    with pytest.raises(gemini.AiUnavailable):
        gemini.generate({"contents": []})


def test_generate_network_error_raises_ai_unavailable(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    def boom(url, **kw):
        raise gemini.httpx2.ConnectTimeout("slow")

    monkeypatch.setattr(gemini.httpx2, "post", boom)
    with pytest.raises(gemini.AiUnavailable):
        gemini.generate({"contents": []})
