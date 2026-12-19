import hashlib
import json
import threading
import time
from collections import deque
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import gemini
from app.db import dhaka_today, get_db, utc_now
from app.engine.ask import (
    ANSWER_SCHEMA,
    CHARGE_BAD,
    DECLINE_TEXT,
    PRINCIPAL_BAD,
    SYSTEM_PROMPT,
    TERMS_BAD,
    TOOL_DECLARATIONS,
    alert_facts,
    assessment_facts,
    loan_fact,
    schedule_facts,
    strip_ids,
    tenor_fact,
    tool_label,
    verify,
)
from app.errors import ApiError
from app.masking import mask_text
from app.models import AskAnswerRow, Borrower
from app.routers.alerts import compute_alerts
from app.routers.assessment import assess, plan_schedule
from app.routers.policy import current_settings
from app.schemas import AskAnswer, AskRequest, paisa

Db = Annotated[Session, Depends(get_db)]
Today = Annotated[date, Depends(dhaka_today)]

MAX_ROUNDS = 1  # ponytail: one tool round (Gemini calls every tool it needs in parallel); saves a call per question under the free-tier per-minute limit
ASKS_PER_MINUTE = 6  # each ask makes 2 Gemini calls; keep the shared free-tier quota safe from a loop
_asks: deque[float] = deque()
_asks_lock = threading.Lock()  # sync endpoints run in a threadpool
router = APIRouter(tags=["ask"])


def _take_slot() -> bool:
    """True and records the ask when fewer than ASKS_PER_MINUTE happened in the last 60 s.

    # ponytail: one in-process window for all clients, single worker; per-client limits or a shared store if
    # deployed with several workers or real traffic
    """
    now = time.monotonic()
    with _asks_lock:
        while _asks and now - _asks[0] >= 60:
            _asks.popleft()
        if len(_asks) >= ASKS_PER_MINUTE:
            return False
        _asks.append(now)
        return True


def _sum(a: int | None, b: int | None) -> int | None:
    return a if b is None else b if a is None else a + b


def _cache_key(borrower_id: str, question: str, body: AskRequest) -> str:
    loan = body.loan
    parts = [borrower_id, " ".join(question.lower().split()), body.lang, str(paisa(loan.principal)),
             str(paisa(loan.service_charge)), str(loan.tenor_weeks)]
    return hashlib.sha256("|".join(parts).encode()).hexdigest()


def _run_tool(name: str, args: dict, db: Session, borrower_id: str, today: date, body: AskRequest):
    """(fact texts, label) from the engine for one Gemini tool call; None for an unknown tool."""
    try:
        if name == "get_assessment":
            return assessment_facts(assess(db, borrower_id)[0]), tool_label(name)
        if name == "get_alerts":
            return alert_facts(compute_alerts(db, borrower_id, today)), tool_label(name)
        if name != "try_loan_terms":
            return None
        principal = Decimal(str(args["principal_taka"])).quantize(Decimal("0.01"))
        tenor = int(args["tenor_weeks"])
        label = tool_label(name, paisa(principal), tenor)
        if principal <= 0:
            return [PRINCIPAL_BAD], label
        assumed = args.get("service_charge_taka") is None
        loan = body.loan
        # the service charge, when not given, is the loan under assessment's rate; our code computes it, not the LLM
        charge = (loan.service_charge / loan.principal * principal if assumed
                  else Decimal(str(args["service_charge_taka"]))).quantize(Decimal("0.01"))
        if charge < 0:
            return [CHARGE_BAD], label
        policy = current_settings(db)
        if not policy.tenor_min_weeks <= tenor <= policy.tenor_max_weeks:
            return [tenor_fact(policy.tenor_min_weeks, policy.tenor_max_weeks)], label
        out, result, _ = plan_schedule(db, borrower_id, today, principal, charge, tenor)
        if result is None:
            return assessment_facts(out), label
        return schedule_facts(result, principal=paisa(principal), service_charge=paisa(charge), tenor_weeks=tenor,
                              assumed_charge=assumed), label
    except (ApiError, KeyError, TypeError, ValueError, InvalidOperation):
        return [TERMS_BAD], tool_label(name)


def _fact_line(f: dict) -> str:
    return f"{f['id']}: {f['text']['en']} | {f['text']['bn']}"


def _parts(response: dict) -> list[dict]:
    return response["candidates"][0].get("content", {}).get("parts", [])


def _ask_gemini(db: Session, borrower_id: str, today: date, body: AskRequest, question: str) -> dict:
    """The live answer as an AskAnswer dict. Raises gemini.AiUnavailable."""
    loan = body.loan
    facts = [loan_fact(paisa(loan.principal), paisa(loan.service_charge), loan.tenor_weeks)]
    f0 = (f"{_fact_line(facts[0])}\nTerms for try_loan_terms: principal_taka={loan.principal}, "
          f"service_charge_taka={loan.service_charge}, tenor_weeks={loan.tenor_weeks}")
    contents = [{"role": "user", "parts": [{"text": f"Answer language: {body.lang}\nQuestion: {question}\n{f0}"}]}]
    system = {"parts": [{"text": SYSTEM_PROMPT}]}
    calls, ms, tokens = [], 0, None

    def generate(request: dict) -> dict:
        nonlocal ms, tokens
        response, took = gemini.generate({"systemInstruction": system, **request})
        ms += took
        tokens = _sum(tokens, response.get("usageMetadata", {}).get("totalTokenCount"))
        return response

    for _ in range(MAX_ROUNDS):
        response = generate({"contents": contents, "tools": [{"functionDeclarations": TOOL_DECLARATIONS}],
                             "generationConfig": {"temperature": 0}})
        called = [p["functionCall"] for p in _parts(response) if "functionCall" in p]
        if not called:
            break
        contents.append(response["candidates"][0]["content"])  # unchanged: parts can carry a thoughtSignature
        replies = []
        for fc in called:
            ran = _run_tool(fc.get("name"), fc.get("args") or {}, db, borrower_id, today, body)
            if ran is None:
                replies.append({"functionResponse": {"name": fc.get("name"), "id": fc.get("id"),
                                                     "response": {"error": "Unknown tool"}}})
                continue
            texts, label = ran
            new = [{"id": f"f{len(facts) + i}", "text": t} for i, t in enumerate(texts)]
            facts += new
            calls.append({"name": fc["name"], "label": label, "fact_ids": [f["id"] for f in new]})
            replies.append({"functionResponse": {"name": fc["name"], "id": fc.get("id"),
                                                 "response": {"facts": [{"id": f["id"], "text": f["text"]["en"]}
                                                                        for f in new]}}})
        contents.append({"role": "user", "parts": replies})

    # facts only in the answer language, so the model copies numbers in the digits the reader sees
    prompt = (f"Answer language: {body.lang}\nQuestion: {question}\nFacts:\n"
              + "\n".join(f"{f['id']}: {f['text'][body.lang]}" for f in facts))
    final = generate({"contents": [{"role": "user", "parts": [{"text": prompt}]}],
                      "generationConfig": {"temperature": 0, "responseMimeType": "application/json",
                                           "responseSchema": ANSWER_SCHEMA}})
    try:
        said = json.loads("".join(p.get("text", "") for p in _parts(final) if not p.get("thought")))
        declared, why = said["declined"] is True, said["decline_reason"]
        sentences = [{"text": strip_ids(s["text"]), "fact_ids": list(s["fact_ids"])} for s in said["sentences"]]
        if not all(isinstance(s["text"], str) for s in sentences):
            raise TypeError
    except (ValueError, KeyError, TypeError, AttributeError):
        declared, why, sentences = False, "none", []

    n = len(sentences)
    if declared and why in DECLINE_TEXT:
        status, reason, shown, checks = "declined", None, [
            {"text": DECLINE_TEXT[why][body.lang], "fact_ids": ["f0"]}], (1, 1)
    else:
        status, reason = verify(sentences, facts, body.lang)
        why = None
        shown, checks = (sentences, (n, n)) if status == "verified" else ([], (n, 0))
    answer = {"status": status, "source": "live", "lang": body.lang, "sentences": shown, "facts": facts,
              "tool_calls": calls, "checks": {"sentences": checks[0], "verified": checks[1]},
              "model": gemini.model_name(), "latency_ms": ms, "tokens": tokens, "answered_at": utc_now()}
    if reason:
        answer["reason"] = reason
    if why:
        answer["decline_reason"] = why
    return AskAnswer(**answer).model_dump(by_alias=True, mode="json", exclude_unset=True)


@router.post("/borrowers/{borrower_id}/ask", response_model=AskAnswer, response_model_by_alias=True,
             response_model_exclude_unset=True)
def ask(borrower_id: str, body: AskRequest, db: Db, today: Today):
    borrower = db.get(Borrower, borrower_id)
    if borrower is None:
        raise ApiError(404, "BORROWER_NOT_FOUND", "Borrower not found.", {"id": borrower_id})
    question = mask_text(body.question.strip(), [borrower.name])
    key = _cache_key(borrower_id, question, body)
    try:
        if not _take_slot():
            raise gemini.AiUnavailable("Ask rate limit reached")
        answer = _ask_gemini(db, borrower_id, today, body, question)
    except gemini.AiUnavailable:
        row = db.scalars(select(AskAnswerRow).where(AskAnswerRow.cache_key == key)
                         .order_by(AskAnswerRow.created_at.desc(), AskAnswerRow.id.desc()).limit(1)).first()
        if row is None:
            raise ApiError(503, "AI_UNAVAILABLE", "The AI service is not available right now.") from None
        return AskAnswer(**{**json.loads(row.answer_json), "source": "saved"})
    if answer["status"] != "unverified":
        db.add(AskAnswerRow(id=uuid4().hex, borrower_id=borrower_id, cache_key=key, answer_json=json.dumps(answer),
                            created_at=utc_now()))
        db.commit()
    return AskAnswer(**answer)
