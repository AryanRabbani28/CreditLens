import hashlib
import logging
from datetime import UTC, date, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db import dhaka_today, get_db
from app.engine.categories import CATEGORIES
from app.main import app
from app.models import Consent, Document, StatementPage, Transaction
from app.routers import documents
from seed import run

FIX = Path(__file__).parent / "fixtures"
RINA = (FIX / "synthetic_statement_rina_4w.pdf").read_bytes()
BREAK = (FIX / "synthetic_statement_balance_break.pdf").read_bytes()
PW = "01000000001"
URL = "/borrowers/rina/documents"


@pytest.fixture
def env():
    engine = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
    run(engine, reset=True, today=date(2026, 12, 21))

    def _db():
        with Session(engine) as s:
            yield s

    app.dependency_overrides[get_db] = _db
    app.dependency_overrides[dhaka_today] = lambda: date(2026, 12, 21)
    yield TestClient(app), engine
    app.dependency_overrides.clear()


def consent(client, borrower="rina"):
    return client.post(f"/borrowers/{borrower}/consent", json={"scope": "statements", "givenBy": "officer"})


def upload(client, data, password=None, url=URL):
    return client.post(url, files={"file": ("s.pdf", data, "application/pdf")}, data={"password": password} if password else {})


def counts(engine):
    with Session(engine) as s:
        return [s.scalar(select(func.count()).select_from(m)) for m in (Document, StatementPage, Transaction)]


def test_consent_created(env):
    client, engine = env
    r = consent(client)
    assert r.status_code == 201
    body = r.json()
    assert set(body) == {"id", "scope", "givenBy", "givenAt"}
    assert body["scope"] == "statements" and body["givenBy"] == "officer"
    with Session(engine) as s:
        assert s.get(Consent, body["id"]).borrower_id == "rina"


def test_consent_unknown_borrower(env):
    client, _ = env
    r = consent(client, "nobody")
    assert r.status_code == 404 and r.json()["error"]["code"] == "BORROWER_NOT_FOUND"


def test_upload_unknown_borrower(env):
    client, _ = env
    r = upload(client, RINA, PW, url="/borrowers/nobody/documents")
    assert r.status_code == 404 and r.json()["error"]["code"] == "BORROWER_NOT_FOUND"


def test_upload_requires_consent(env):
    client, engine = env
    r = upload(client, RINA, PW)
    assert r.status_code == 403 and r.json()["error"]["code"] == "CONSENT_REQUIRED"
    assert counts(engine) == [0, 0, 0]


def test_happy_path(env):
    client, engine = env
    consent(client)
    r = upload(client, RINA, PW)
    assert r.status_code == 201
    body = r.json()
    assert body["pageCount"] == 2 and body["rowCount"] == 33 and body["warnings"] == []
    assert body["dateFrom"] and body["dateTo"]
    assert PW not in r.text
    with Session(engine) as s:
        doc = s.scalars(select(Document)).one()
        assert doc.id == body["documentId"] and doc.sha256 == hashlib.sha256(RINA).hexdigest()
        pages = s.scalars(select(StatementPage).order_by(StatementPage.page)).all()
        assert [p.page for p in pages] == [1, 2]
        assert all(p.png_raw[:4] == b"\x89PNG" and p.png_masked[:4] == b"\x89PNG" and p.pii_boxes for p in pages)
        txns = s.scalars(select(Transaction)).all()
        assert len(txns) == 33
        assert all(t.provenance == "observed" and t.time is not None for t in txns)
        assert all(t.fee_paisa <= 0 and t.bbox_x1 > t.bbox_x0 for t in txns)
        assert {t.page for t in txns} == {1, 2}


def test_upload_categorises_every_row(env):
    client, engine = env
    consent(client)
    upload(client, RINA, PW)
    with Session(engine) as s:
        txns = s.scalars(select(Transaction)).all()
    assert txns and all(t.category in CATEGORIES and t.category_reason for t in txns)
    assert all(0 <= t.category_confidence <= 1 for t in txns)


def test_balance_break_warning(env):
    client, _ = env
    consent(client)
    r = upload(client, BREAK)
    assert r.status_code == 201
    assert r.json()["warnings"] == [{"code": "balance_inconsistency", "page": 1, "rowIndex": 5}]


@pytest.mark.parametrize("password, code", [(None, "PASSWORD_REQUIRED"), ("wrong-secret-123", "WRONG_PASSWORD")])
def test_password_failures(env, password, code):
    client, engine = env
    consent(client)
    r = upload(client, RINA, password)
    assert r.status_code == 422 and r.json()["error"]["code"] == code
    assert "wrong-secret-123" not in r.text
    assert counts(engine) == [0, 0, 0]


def test_password_never_logged(env, caplog):
    client, _ = env
    consent(client)
    with caplog.at_level(logging.DEBUG):
        upload(client, RINA, "wrong-secret-123")
        upload(client, RINA, PW)
    assert "wrong-secret-123" not in caplog.text and PW not in caplog.text


def test_not_a_pdf(env):
    client, engine = env
    consent(client)
    r = upload(client, b"hello world")
    assert r.status_code == 415 and r.json()["error"]["code"] == "UNSUPPORTED_FILE"
    assert counts(engine) == [0, 0, 0]


def test_too_large(env, monkeypatch):
    client, _ = env
    consent(client)
    monkeypatch.setattr(documents, "MAX_UPLOAD_BYTES", 1000)
    r = upload(client, RINA, PW)
    assert r.status_code == 413 and r.json()["error"]["code"] == "FILE_TOO_LARGE"


def test_duplicate_upload_race(env, monkeypatch):
    client, engine = env
    consent(client)
    real_parse = documents.parse_pdf

    def racing_parse(data, password):
        # the "other request" commits the same statement while this one is still parsing
        with Session(engine) as s:
            s.add(Document(id="other", borrower_id="rina", kind="bkash_pdf", page_count=2,
                           uploaded_at=datetime.now(UTC), sha256=hashlib.sha256(data).hexdigest()))
            s.commit()
        return real_parse(data, password)

    monkeypatch.setattr(documents, "parse_pdf", racing_parse)
    r = upload(client, RINA, PW)
    assert r.status_code == 409 and r.json()["error"]["code"] == "DUPLICATE_DOCUMENT"
    assert r.json()["error"]["details"] == {"documentId": "other"}
    assert counts(engine) == [1, 0, 0]


def test_duplicate_upload(env):
    client, engine = env
    consent(client)
    first = upload(client, RINA, PW).json()
    r = upload(client, RINA, PW)
    assert r.status_code == 409 and r.json()["error"]["code"] == "DUPLICATE_DOCUMENT"
    assert r.json()["error"]["details"] == {"documentId": first["documentId"]}
    assert counts(engine) == [1, 2, 33]


def test_warning_omits_null_fields(env, monkeypatch):
    client, _ = env
    consent(client)
    real_parse = documents.parse_pdf

    def parse(data, password):
        parsed = real_parse(data, password)
        parsed["warnings"].append("totals_mismatch")
        return parsed

    monkeypatch.setattr(documents, "parse_pdf", parse)
    r = upload(client, RINA, PW)
    assert r.status_code == 201 and r.json()["warnings"] == [{"code": "totals_mismatch"}]


def test_overlapping_statement_flags_possible_duplicate(env):
    client, engine = env
    consent(client)
    first = upload(client, RINA, PW).json()
    r = upload(client, BREAK)
    assert r.status_code == 201
    body = r.json()
    assert len([w for w in body["warnings"] if w["code"] == "possible_duplicate"]) == 33
    with Session(engine) as s:
        for doc_id, flagged in ((body["documentId"], True), (first["documentId"], False)):
            txns = s.scalars(select(Transaction).where(Transaction.document_id == doc_id)).all()
            assert len(txns) == 33
            assert all(("possible_duplicate" in t.flags) == flagged for t in txns)


def test_oversize_body_rejected_before_routing(env, monkeypatch):
    client, _ = env
    monkeypatch.setattr(documents, "MAX_UPLOAD_BYTES", 1000)
    r = upload(client, b"%PDF-" + b"0" * 100_000, url="/borrowers/no-such-borrower/documents")
    assert r.status_code == 413 and r.json()["error"]["code"] == "FILE_TOO_LARGE"


def test_chunked_oversize_body_rejected(env, monkeypatch):
    # Unknown borrower: only the middleware can answer 413 (the endpoint would say 404).
    client, engine = env
    monkeypatch.setattr(documents, "MAX_UPLOAD_BYTES", 1000)
    head =b'--B\r\nContent-Disposition: form-data; name="file"; filename="s.pdf"\r\nContent-Type: application/pdf\r\n\r\n%PDF-'
    parts = [head] + [b"0" * 1000] * 100 + [b"\r\n--B--\r\n"]
    r = client.post("/borrowers/no-such-borrower/documents", content=(p for p in parts), headers={"content-type": "multipart/form-data; boundary=B"})
    assert "content-length" not in r.request.headers
    assert r.status_code == 413 and r.json()["error"]["code"] == "FILE_TOO_LARGE"
    assert counts(engine) == [0, 0, 0]


def test_non_numeric_content_length(env):
    client, _ = env
    r = client.post(URL, content=b"x", headers={"content-length": "abc"})
    assert r.status_code == 400 and r.json()["error"]["code"] == "INVALID_CONTENT_LENGTH"


def test_normal_upload_under_limit_middleware(env):
    client, _ = env
    consent(client)
    assert upload(client, RINA, PW).status_code == 201


def test_revoke_consent(env):
    client, _ = env
    consent(client)
    url = "/borrowers/rina/consent/statements"
    assert client.delete(url).status_code == 204
    r = upload(client, RINA, PW)
    assert r.status_code == 403 and r.json()["error"]["code"] == "CONSENT_REQUIRED"
    r = client.delete(url)
    assert r.status_code == 404 and r.json()["error"]["code"] == "CONSENT_NOT_FOUND"
    r = client.delete("/borrowers/nobody/consent/statements")
    assert r.status_code == 404 and r.json()["error"]["code"] == "BORROWER_NOT_FOUND"
