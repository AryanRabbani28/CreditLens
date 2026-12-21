import copy
import json
import re

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import gemini
from app.engine.ask import STATEMENTS_WITHDRAWN
from app.models import Base, Transaction
from app.routers import ask as ask_router
from tests.test_schedule_api import LOAN, rina

REQ = {"question": "Can Rina afford a bigger loan?", "lang": "en", "loan": LOAN}
F0 = "Loan under assessment: principal BDT 20,000, service charge BDT 2,400, total repayment BDT 22,400, 16 weeks"


@pytest.fixture(autouse=True)
def _reset_rate_limit():
    ask_router._asks.clear()


def calls(*specs):
    """A tool step reply: one functionCall part per (name, args)."""
    parts = [{"functionCall": {"name": n, "args": a, "id": f"c{i}"}, "thoughtSignature": "sig"}
             for i, (n, a) in enumerate(specs)]
    return {"candidates": [{"content": {"role": "model", "parts": parts}}], "usageMetadata": {"totalTokenCount": 10}}


def call(name, args):
    return calls((name, args))


def none():
    return {"candidates": [{"content": {"role": "model", "parts": [{"text": "NONE"}]}}],
            "usageMetadata": {"totalTokenCount": 3}}


def say(obj):
    return {"candidates": [{"content": {"role": "model", "parts": [{"text": json.dumps(obj)}]}}],
            "usageMetadata": {"totalTokenCount": 7}}


def answer(*sentences, out_of_scope=False):
    return say({"out_of_scope": out_of_scope, "sentences": [{"text": t, "fact_ids": ids} for t, ids in sentences]})


GOOD = answer(("The loan under assessment is BDT 20,000 over 16 weeks.", ["f0"]))
BN_GOOD = answer(("মূল্যায়নাধীন ঋণ BDT ২০,০০০।", ["f0"]))
BAD = answer(("The instalment is BDT 99,999.", ["f0"]))


class Fake:
    """Scripted stand-in for gemini.generate: returns each response in turn and records the request bodies."""

    def __init__(self, *responses):
        self.responses, self.bodies = list(responses), []

    def __call__(self, body):
        self.bodies.append(copy.deepcopy(body))
        r = self.responses.pop(0)
        if isinstance(r, Exception):
            raise r
        return r, 5, "fake-model"


def ask(client, fake, monkeypatch, who="rina", **over):
    monkeypatch.setattr(gemini, "generate", fake)
    return client.post(f"/borrowers/{who}/ask", json={**REQ, **over})


def prompt(body):
    return body["contents"][0]["parts"][0]["text"]


def test_tool_call_then_cited_answer_is_verified(env, monkeypatch):
    fake = Fake(call("try_loan_terms", {"principal_taka": 30000, "tenor_weeks": 46}), GOOD)
    r = ask(rina(env), fake, monkeypatch)
    assert r.status_code == 200
    a = r.json()
    assert a["status"] == "verified" and a["lang"] == "en"
    assert a["sentences"] == [{"text": "The loan under assessment is BDT 20,000 over 16 weeks.", "factIds": ["f0"]}]
    assert a["facts"][0] == {"id": "f0", "text": {"en": F0, "bn": a["facts"][0]["text"]["bn"]}}
    [tc] = a["toolCalls"]
    assert tc["name"] == "try_loan_terms" and tc["label"]["en"] == "Tried loan terms: principal BDT 30,000, 46 weeks"
    terms = next(f for f in a["facts"] if f["id"] == tc["factIds"][0])["text"]["en"]
    assert terms.startswith("Terms tried: principal BDT 30,000, service charge BDT 3,600 (assumed at the same rate")
    assert any("Room left between the recommended maximum and the equal instalment" in f["text"]["en"]
               or "above the recommended maximum by" in f["text"]["en"] for f in a["facts"] if f["id"] in tc["factIds"])
    assert a["checks"] == {"sentences": 1, "verified": 1}
    assert a["latencyMs"] == 10 and a["tokens"] == 17 and a["model"] == "fake-model" and a["answeredAt"]
    assert not {"reason", "declineReason", "source"} & set(a)
    # step 1 offers the tool, step 2 is a fresh JSON call that carries the engine facts too
    first, final = fake.bodies
    assert "tools" in first and "tools" not in final and first["generationConfig"]["temperature"] == 0
    assert final["generationConfig"]["responseMimeType"] == "application/json"
    assert f"{tc['factIds'][0]}: Terms tried" in prompt(final)


def test_no_tool_needed_still_answers_from_the_whole_profile(env, monkeypatch):
    fake = Fake(none(), GOOD)
    a = ask(rina(env), fake, monkeypatch).json()
    assert a["status"] == "verified" and a["toolCalls"] == []
    text = prompt(fake.bodies[1])
    for expected in ("The borrower's occupation: Tea-stall owner", "Conservative business income (P25)",
                     "Deducted for business expenses: BDT 4,729 a week (observed)",
                     "Room left between the recommended maximum and the equal instalment: BDT 58.09 a week",
                     "Lean weeks: 3 of 16", "Lean week starting", "Average weekly business income",
                     "Forecast for the week of", "P50", "Declared household expense", "Declared existing loan instalment",
                     "Halkhata ledger", "Possible duplicates", "No open alerts", "No decision recorded yet",
                     "Lender policy: the weekly instalment must be between", "Tenor must be 12–52 weeks"):
        assert expected in text, expected
    assert "household_expense" not in text and "2026-" not in text  # no raw keys or ISO dates
    assert "Terms tried" not in text and "Answer language: en" in text


def test_at_most_three_tool_calls_and_unknown_tools_are_ignored(env, monkeypatch):
    specs = [("try_loan_terms", {"principal_taka": 12000 * i, "tenor_weeks": 20}) for i in (1, 2, 3, 4)]
    a = ask(rina(env), Fake(calls(*specs), GOOD), monkeypatch).json()
    assert len(a["toolCalls"]) == 3
    a = ask(rina(env), Fake(call("drop_tables", {}), GOOD), monkeypatch).json()
    assert a["toolCalls"] == []


def test_no_names_lender_or_descriptions_leave_the_building(env, monkeypatch):
    client = rina(env)
    name = client.get("/borrowers/rina").json()["name"]
    fake = Fake(call("try_loan_terms", {"principal_taka": 30000, "tenor_weeks": 46}), GOOD)
    ask(client, fake, monkeypatch, question=f"Can {name} afford 30,000?")
    sent = json.dumps(fake.bodies, ensure_ascii=False)
    assert not any(re.search(rf"\b{w}\b", sent, re.IGNORECASE) for w in name.split() if len(w) > 1)
    assert "NGO" not in sent and "TRX ID" not in sent
    with Session(env[1]) as db:
        assert not any(d in sent for d in db.scalars(select(Transaction.description)).all())


def test_insufficient_evidence_borrower_still_gets_an_answer(env, monkeypatch):
    fake = Fake(none(), answer(("There is not enough evidence to estimate repayment capacity yet.", [])))
    r = ask(env[0], fake, monkeypatch, who="ayesha")
    assert r.status_code == 200 and r.json()["status"] == "verified"
    facts = [f["text"]["en"] for f in r.json()["facts"]]
    assert any(f.startswith("Insufficient evidence") for f in facts) and "No decision recorded yet." in facts
    assert any(f.startswith("No forecast of business income") for f in facts)


def test_withdrawn_statement_consent_keeps_declarations_and_policy(env, monkeypatch):
    client = rina(env)
    assert client.delete("/borrowers/rina/consent/statements").status_code == 204
    r = ask(client, Fake(none(), GOOD), monkeypatch)
    assert r.status_code == 200
    facts = [f["text"]["en"] for f in r.json()["facts"]]
    assert STATEMENTS_WITHDRAWN["en"] in facts
    assert any(f.startswith("Declared household expense") for f in facts)
    assert any(f.startswith("Lender policy") for f in facts)
    assert not any(f.startswith(("Lean weeks", "Forecast for", "Halkhata", "Conservative")) for f in facts)


def test_withdrawn_ledger_consent_is_a_fact_not_an_error(env, monkeypatch):
    client = rina(env)
    assert client.delete("/borrowers/rina/consent/ledger").status_code == 204
    facts = [f["text"]["en"] for f in ask(client, Fake(none(), GOOD), monkeypatch).json()["facts"]]
    assert "The borrower withdrew consent for the halkhata ledger, so no ledger figures are available." in facts
    assert any(f.startswith("Lean weeks") for f in facts)


def test_bangla_facts_are_bangla(env, monkeypatch):
    a = ask(rina(env), Fake(none(), BN_GOOD), monkeypatch, lang="bn").json()
    for f in a["facts"]:
        letters = re.sub(r"BDT|P\d+|Tea-stall owner", "", f["text"]["bn"])
        assert not re.search("[A-Za-z]", letters), f["text"]["bn"]


def test_number_not_in_facts_is_repaired_once_then_unverified(env, monkeypatch):
    fake = Fake(none(), BAD, BAD)
    a = ask(rina(env), fake, monkeypatch).json()
    assert a["status"] == "unverified" and a["reason"] == "UNKNOWN_NUMBER" and a["sentences"] == []
    assert a["checks"] == {"sentences": 1, "verified": 0} and a["facts"][0]["id"] == "f0"
    assert len(fake.bodies) == 3 and a["latencyMs"] == 15 and a["tokens"] == 3 + 7 + 7


def test_repair_call_shows_the_reply_and_the_failed_sentence_and_can_succeed(env, monkeypatch):
    fake = Fake(none(), BAD, GOOD)
    a = ask(rina(env), fake, monkeypatch).json()
    assert a["status"] == "verified" and a["sentences"][0]["factIds"] == ["f0"]
    repair = fake.bodies[2]
    assert prompt(repair) == prompt(fake.bodies[1])
    reply, complaint = repair["contents"][1], repair["contents"][2]
    assert reply["role"] == "model" and "99,999" in reply["parts"][0]["text"]
    assert complaint["role"] == "user" and 'Sentence 1: "The instalment is BDT 99,999."' in complaint["parts"][0]["text"]
    assert repair["generationConfig"] == fake.bodies[1]["generationConfig"]


def test_bad_json_is_repaired_then_no_answer(env, monkeypatch):
    junk = {"candidates": [{"content": {"parts": [{"text": "ok"}]}}]}
    a = ask(rina(env), Fake(none(), junk, junk), monkeypatch).json()
    assert a["status"] == "unverified" and a["reason"] == "NO_ANSWER"


def test_out_of_scope_reply_is_geminis_own_words(env, monkeypatch):
    own = "I can only help with this borrower's finances, evidence and loan."
    fake = Fake(none(), answer((own, []), out_of_scope=True))
    a = ask(rina(env), fake, monkeypatch, question="Who won the cricket match?").json()
    assert a["status"] == "declined" and a["sentences"] == [{"text": own, "factIds": []}]
    assert a["checks"] == {"sentences": 1, "verified": 1} and "declineReason" not in a and len(fake.bodies) == 2


def test_out_of_scope_reply_is_still_checked(env, monkeypatch):
    fake = Fake(none(), answer(("You should approve it anyway.", []), out_of_scope=True), answer(("Fine.", []), out_of_scope=True))
    a = ask(rina(env), fake, monkeypatch).json()
    assert a["status"] == "declined" and a["sentences"][0]["text"] == "Fine."


def test_nothing_is_stored_and_the_same_question_calls_gemini_again(env, monkeypatch):
    client = rina(env)
    first, second = Fake(none(), GOOD), Fake(none(), GOOD)
    ask(client, first, monkeypatch)
    ask(client, second, monkeypatch)
    assert len(first.bodies) == 2 and len(second.bodies) == 2
    assert "ask_answers" not in Base.metadata.tables
    # and when Gemini then fails, there is nothing to serve
    assert ask(client, Fake(gemini.AiUnavailable()), monkeypatch).status_code == 503


def test_503_when_gemini_fails(env, monkeypatch):
    r = ask(rina(env), Fake(gemini.AiUnavailable()), monkeypatch)
    assert r.status_code == 503
    assert r.json()["error"] == {"code": "AI_UNAVAILABLE", "message": "The AI service is not available right now.",
                                 "details": {}}


def test_phone_number_is_masked_before_gemini(env, monkeypatch):
    fake = Fake(none(), GOOD)
    ask(rina(env), fake, monkeypatch, question="Call 01712345678 about the loan")
    sent = json.dumps(fake.bodies)
    assert "01712345678" not in sent and "017******78" in prompt(fake.bodies[0])


def test_out_of_range_tenor_fact_is_bangla(env, monkeypatch):
    fake = Fake(call("try_loan_terms", {"principal_taka": 30000, "tenor_weeks": 3}), BN_GOOD)
    a = ask(rina(env), fake, monkeypatch, lang="bn").json()
    fact = next(f for f in a["facts"] if f["id"] == a["toolCalls"][0]["factIds"][0])["text"]
    assert fact["en"].startswith("Tenor must be") and not re.search("[A-Za-z]", fact["bn"])


def test_rate_limit_is_503_without_calling_gemini(env, monkeypatch):
    client = rina(env)
    for _ in range(ask_router.ASKS_PER_MINUTE):
        assert ask(client, Fake(none(), GOOD), monkeypatch).status_code == 200
    fake = Fake()
    monkeypatch.setattr(gemini, "generate", fake)
    assert client.post("/borrowers/rina/ask", json=REQ).status_code == 503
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
    posted = []
    monkeypatch.setattr(gemini.httpx2, "post", lambda *a, **k: posted.append(a))
    with pytest.raises(gemini.AiUnavailable):
        gemini.generate({"contents": []})
    assert posted == []


class _Resp:
    def __init__(self, status, body):
        self.status_code, self._body = status, body

    def json(self):
        return self._body


OK = _Resp(200, {"candidates": [{"content": {"parts": []}}]})


def _models(monkeypatch, *responses):
    """Make httpx2.post return/raise each response in turn; returns the list of (model, timeout) it was called with."""
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    monkeypatch.delenv("GEMINI_FALLBACK_MODEL", raising=False)
    seen, queue = [], list(responses)

    def post(url, **kw):
        seen.append((url.split("/models/")[1].split(":")[0], kw["timeout"], kw))
        r = queue.pop(0)
        if isinstance(r, Exception):
            raise r
        return r

    monkeypatch.setattr(gemini.httpx2, "post", post)
    return seen


def test_generate_sends_the_key_in_a_header_and_reports_the_model(monkeypatch):
    seen = _models(monkeypatch, OK)
    body, ms, model = gemini.generate({"contents": []})
    assert body["candidates"] and ms >= 0 and model == gemini.model_name()
    [(name, timeout, kw)] = seen
    assert name == gemini.model_name() and timeout == 15
    assert "test-key" not in str(name) and kw["headers"]["x-goog-api-key"] == "test-key"


@pytest.mark.parametrize("failure", [_Resp(500, {}), _Resp(200, {"candidates": []}), _Resp(200, {}),
                                     gemini.httpx2.ConnectTimeout("slow")])
def test_generate_falls_back_to_the_second_model_once(monkeypatch, failure):
    seen = _models(monkeypatch, failure, OK)
    _, _, model = gemini.generate({"contents": []})
    assert [m for m, _, _ in seen] == [gemini.model_name(), "gemini-2.5-flash"] and model == "gemini-2.5-flash"


def test_generate_raises_when_both_models_fail(monkeypatch):
    seen = _models(monkeypatch, _Resp(500, {}), gemini.httpx2.ConnectTimeout("slow"))
    with pytest.raises(gemini.AiUnavailable):
        gemini.generate({"contents": []})
    assert len(seen) == 2


def test_generate_skips_a_fallback_equal_to_the_main_model(monkeypatch):
    seen = _models(monkeypatch, _Resp(500, {}))
    monkeypatch.setenv("GEMINI_FALLBACK_MODEL", gemini.model_name())
    with pytest.raises(gemini.AiUnavailable):
        gemini.generate({"contents": []})
    assert len(seen) == 1
