import hashlib
import re
from datetime import UTC, datetime
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, UploadFile
from pydantic.alias_generators import to_camel
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import get_db
from app.engine.categorise import categorise
from app.engine.parser import ParseError, parse_pdf
from app.errors import ApiError
from app.models import Borrower, Consent, Document, StatementPage, Transaction
from app.schemas import DocumentSummary, DocumentWarning

Db = Annotated[Session, Depends(get_db)]

MAX_UPLOAD_BYTES = 10 * 1024 * 1024
TRX_ID = re.compile(r"TRX ID: ([A-Z0-9]+)")

router = APIRouter(prefix="/borrowers", tags=["documents"])


@router.post("/{borrower_id}/documents", response_model=DocumentSummary, status_code=201, response_model_by_alias=True,
             response_model_exclude_none=True)
def upload_document(
    borrower_id: str,
    db: Db,
    file: Annotated[UploadFile, File()],
    password: Annotated[str | None, Form()] = None,
):
    if db.get(Borrower, borrower_id) is None:
        raise ApiError(404, "BORROWER_NOT_FOUND", "Borrower not found.", {"id": borrower_id})
    consented = db.scalar(
        select(Consent.id).where(
            Consent.borrower_id == borrower_id, Consent.scope == "statements", Consent.revoked_at.is_(None)
        ).limit(1)
    )
    if consented is None:
        raise ApiError(403, "CONSENT_REQUIRED", "Record the borrower's consent before uploading statements.")
    data = file.file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise ApiError(413, "FILE_TOO_LARGE", "The file is larger than 10 MB.")
    return ingest_statement(db, borrower_id, data, password)


def ingest_statement(db: Session, borrower_id: str, data: bytes, password: str | None) -> DocumentSummary:
    if not data.startswith(b"%PDF-"):
        raise ApiError(415, "UNSUPPORTED_FILE", "Upload a bKash statement PDF.")
    digest = hashlib.sha256(data).hexdigest()
    existing = db.scalar(select(Document.id).where(Document.borrower_id == borrower_id, Document.sha256 == digest))
    if existing is not None:
        raise ApiError(409, "DUPLICATE_DOCUMENT", "This statement was already uploaded.", {"documentId": existing})
    # ponytail: rendering in the request is fine up to ~20 pages (~0.25 s/page); move to a background
    # task (bytes + password held in memory only) if uploads get slow.
    try:
        parsed = parse_pdf(data, password)  # the password is used once here, never stored, logged or returned
    except ParseError as err:
        raise ApiError(422, err.code.upper(), err.message, {to_camel(k): v for k, v in err.details.items()}) from None

    rows = parsed["rows"]
    known = {
        m.group(1)
        for (d,) in db.execute(
            select(Transaction.description).join(Document, Transaction.document_id == Document.id)
            .where(Document.borrower_id == borrower_id)
        )
        if (m := TRX_ID.search(d))
    }
    for r in rows:  # flag only; never drop or merge, the officer confirms
        m = TRX_ID.search(r["description"])
        if m and m.group(1) in known:
            r["flags"] = [*r["flags"], "possible_duplicate"]
    now = datetime.now(UTC)
    doc_id = uuid4().hex
    db.add(Document(id=doc_id, borrower_id=borrower_id, kind="bkash_pdf", uploaded_at=now,
                    page_count=len(parsed["pages"]), sha256=digest))
    db.add_all(
        StatementPage(document_id=doc_id, page=p["page"], width_pt=p["width_pt"], height_pt=p["height_pt"],
                      pii_boxes=p["pii_boxes"], png_raw=p["png_raw"], png_masked=p["png_masked"])
        for p in parsed["pages"]
    )
    for r in rows:
        c = categorise(r["description"], r["direction"])
        r.update(category=c["category"], category_confidence=c["confidence"], category_reason=c["reason"])
    db.add_all(
        Transaction(id=uuid4().hex, document_id=doc_id, provenance="observed", **r) for r in rows
    )
    try:
        db.commit()  # one transaction: a failure above or here saves nothing
    except IntegrityError:
        db.rollback()  # a concurrent identical upload won the race
        existing = db.scalar(select(Document.id).where(Document.borrower_id == borrower_id, Document.sha256 == digest))
        if existing is None:
            raise
        raise ApiError(409, "DUPLICATE_DOCUMENT", "This statement was already uploaded.", {"documentId": existing}) from None

    warnings = [DocumentWarning(code=w) for w in parsed["warnings"]]
    warnings += [
        DocumentWarning(code="balance_inconsistency", page=r["page"], row_index=r["row_index"])
        for r in rows if "balance_inconsistency" in r["flags"]
    ]
    warnings += [
        DocumentWarning(code="possible_duplicate", page=r["page"], row_index=r["row_index"])
        for r in rows if "possible_duplicate" in r["flags"]
    ]
    period = parsed["period"]
    dates = [r["date"] for r in rows]
    date_from, date_to = period if period else (min(dates), max(dates))
    return DocumentSummary(document_id=doc_id, page_count=len(parsed["pages"]), row_count=len(rows),
                           date_from=date_from, date_to=date_to, warnings=warnings)
