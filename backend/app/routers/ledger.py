import io
from datetime import UTC, datetime
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Response, UploadFile
from PIL import Image, ImageOps, UnidentifiedImageError
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.digit_model import Reader, get_reader
from app.engine.digits import read_amount, read_whole_amount
from app.errors import ApiError
from app.models import (
    Borrower,
    Consent,
    LedgerEntry,
    LedgerEntryReading,
    LedgerPhoto,
    LedgerPhotoImage,
)
from app.schemas import (
    LedgerEntryIn,
    LedgerEntryOut,
    LedgerOut,
    LedgerPhotoOut,
    LedgerReadIn,
    LedgerReadOut,
    taka,
)

Db = Annotated[Session, Depends(get_db)]

router = APIRouter(tags=["ledger"])

MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_PIXELS = 40_000_000  # refuses decompression bombs before decoding
LONGEST_SIDE = 2000  # stored pages are scaled down to this; enough to read handwriting
MIN_BOX = 0.02  # a box narrower or shorter than this share of the photo holds no readable amount


def _ledger_consent(db: Session, borrower_id: str) -> bool:
    return db.scalar(
        select(Consent.id).where(
            Consent.borrower_id == borrower_id, Consent.scope == "ledger", Consent.revoked_at.is_(None)
        ).limit(1)
    ) is not None


def _photo(db: Session, photo_id: str) -> LedgerPhoto:
    photo = db.get(LedgerPhoto, photo_id)
    if photo is None:
        raise ApiError(404, "PHOTO_NOT_FOUND", "Ledger photo not found.", {"id": photo_id})
    if not _ledger_consent(db, photo.borrower_id):
        raise ApiError(403, "CONSENT_WITHDRAWN", "Ledger consent was withdrawn.")
    return photo


def _photo_out(p: LedgerPhoto, has_image: bool) -> LedgerPhotoOut:
    return LedgerPhotoOut(id=p.id, width=p.width, height=p.height, taken_at=p.taken_at, synthetic=p.synthetic,
                          url=f"/ledger/photos/{p.id}/image" if has_image else None)


def _entry_out(e: dict) -> LedgerEntryOut:
    return LedgerEntryOut(id=e["id"], photo_id=e["photo_id"], n=e["n"], date=e["date"], amount=taka(e["amount_paisa"]),
                          type=e["type"], note=e["note"], marker=e["marker"], provenance="declared",
                          reading=e.get("reading"))


def _box(box: list[float]) -> tuple[float, float, float, float]:
    x0, y0, x1, y1 = box
    if x1 - x0 < MIN_BOX or y1 - y0 < MIN_BOX:
        raise ApiError(422, "BAD_BOX", "Draw the box around one amount, left to right and top to bottom.")
    return x0, y0, x1, y1


def load_ledger(db: Session, borrower_id: str) -> tuple[list[LedgerPhoto], list[dict]]:
    """Photos and entries (engine dicts, paisa), ordered by date. Raises on unknown borrower or withdrawn consent."""
    if db.get(Borrower, borrower_id) is None:
        raise ApiError(404, "BORROWER_NOT_FOUND", "Borrower not found.", {"id": borrower_id})
    photos = db.scalars(
        select(LedgerPhoto).where(LedgerPhoto.borrower_id == borrower_id).order_by(LedgerPhoto.taken_at)
    ).all()
    if not photos:
        return [], []
    # withdrawing ledger consent stops serving stored photos and entries; nothing is deleted
    if not _ledger_consent(db, borrower_id):
        raise ApiError(403, "CONSENT_WITHDRAWN", "Ledger consent was withdrawn.")
    rows = db.execute(
        select(LedgerEntry, LedgerEntryReading)
        .outerjoin(LedgerEntryReading, LedgerEntryReading.entry_id == LedgerEntry.id)
        .where(LedgerEntry.photo_id.in_([p.id for p in photos]))
        .order_by(LedgerEntry.date, LedgerEntry.photo_id, LedgerEntry.n)
    ).all()
    return list(photos), [
        {"id": e.id, "photo_id": e.photo_id, "n": e.n, "date": e.date, "amount_paisa": e.amount_paisa,
         "type": e.type, "note": e.note, "marker": {"x": e.marker_x, "y": e.marker_y},
         "reading": r and {"text": r.model_text, "confidence": r.model_confidence, "model": r.model}}
        for e, r in rows
    ]


@router.get("/borrowers/{borrower_id}/ledger", response_model=LedgerOut, response_model_by_alias=True)
def get_ledger(borrower_id: str, db: Db):
    photos, entries = load_ledger(db, borrower_id)
    with_image = set(db.scalars(
        select(LedgerPhotoImage.photo_id).where(LedgerPhotoImage.photo_id.in_([p.id for p in photos]))
    )) if photos else set()
    return LedgerOut(photos=[_photo_out(p, p.id in with_image) for p in photos],
                     entries=[_entry_out(e) for e in entries])


@router.post("/borrowers/{borrower_id}/ledger/photos", response_model=LedgerPhotoOut, status_code=201,
             response_model_by_alias=True)
def upload_photo(borrower_id: str, db: Db, file: Annotated[UploadFile, File()]):
    if db.get(Borrower, borrower_id) is None:
        raise ApiError(404, "BORROWER_NOT_FOUND", "Borrower not found.", {"id": borrower_id})
    if not _ledger_consent(db, borrower_id):
        raise ApiError(403, "CONSENT_REQUIRED", "Record the borrower's ledger consent before uploading photos.")
    data = file.file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise ApiError(413, "FILE_TOO_LARGE", "The file is larger than 10 MB.")
    try:
        img = Image.open(io.BytesIO(data))
        if img.format not in ("JPEG", "PNG", "WEBP") or img.width * img.height > MAX_PIXELS:
            raise UnidentifiedImageError
        img = ImageOps.exif_transpose(img).convert("RGB")  # phones store rotation in EXIF
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise ApiError(415, "UNSUPPORTED_FILE", "Upload a photo of the ledger page (JPEG, PNG or WebP).") from None
    img.thumbnail((LONGEST_SIDE, LONGEST_SIDE))
    out = io.BytesIO()
    img.save(out, "JPEG", quality=88)  # re-encoding drops EXIF: no location, phone or time stamp is kept

    photo = LedgerPhoto(id=uuid4().hex, borrower_id=borrower_id, width=img.width, height=img.height,
                        taken_at=datetime.now(UTC), synthetic=False)
    db.add(photo)
    db.add(LedgerPhotoImage(photo_id=photo.id, content_type="image/jpeg", content=out.getvalue()))
    db.commit()
    return _photo_out(photo, True)


@router.get("/ledger/photos/{photo_id}/image")
def get_photo_image(photo_id: str, db: Db):
    _photo(db, photo_id)
    image = db.get(LedgerPhotoImage, photo_id)
    if image is None:
        raise ApiError(404, "PHOTO_NOT_FOUND", "Ledger photo not found.", {"id": photo_id})
    return Response(content=image.content, media_type=image.content_type, headers={"Cache-Control": "no-store"})


@router.post("/ledger/photos/{photo_id}/read", response_model=LedgerReadOut, response_model_by_alias=True)
def read_photo_amount(photo_id: str, body: LedgerReadIn, db: Db, reader: Annotated[Reader, Depends(get_reader)]):
    """Reads the amount inside the officer's box. Saves nothing: the officer confirms or edits it first."""
    _photo(db, photo_id)
    x0, y0, x1, y1 = _box(body.box)
    image = db.get(LedgerPhotoImage, photo_id)
    if image is None:
        raise ApiError(404, "PHOTO_NOT_FOUND", "This ledger page has no uploaded photo.", {"id": photo_id})
    img = Image.open(io.BytesIO(image.content))
    crop = img.crop((round(x0 * img.width), round(y0 * img.height), round(x1 * img.width), round(y1 * img.height)))
    if reader.recognise:  # whole box at once: no cutting touching or shadowed digits apart
        result = read_whole_amount(crop, reader.recognise)
        model = {"name": reader.amount_info["name"], "test_accuracy": reader.amount_info["test_exact"]}
    else:
        result = read_amount(crop, reader.classify)
        model = {"name": reader.info["name"], "test_accuracy": reader.info["test_accuracy"]}
    return LedgerReadOut(**result, model=model)


@router.post("/ledger/photos/{photo_id}/entries", response_model=LedgerEntryOut, status_code=201,
             response_model_by_alias=True)
def add_entry(photo_id: str, body: LedgerEntryIn, db: Db):
    """The officer's confirmed line. Always declared: a photo shows what was written, not that it is true."""
    photo = _photo(db, photo_id)
    x0, y0, x1, y1 = _box(body.box)
    n = (db.scalar(select(func.max(LedgerEntry.n)).where(LedgerEntry.photo_id == photo.id)) or 0) + 1
    entry = LedgerEntry(id=uuid4().hex, photo_id=photo.id, n=n, date=body.date, amount_paisa=round(body.amount * 100),
                        type=body.type, note=body.note, marker_x=round((x0 + x1) / 2, 4),
                        marker_y=round((y0 + y1) / 2, 4), provenance="declared")
    db.add(entry)
    reading = None
    if body.reading is not None:
        db.add(LedgerEntryReading(entry_id=entry.id, model=body.reading.model, model_text=body.reading.text,
                                  model_confidence=body.reading.confidence))
        reading = {"text": body.reading.text, "confidence": body.reading.confidence, "model": body.reading.model}
    db.commit()
    return _entry_out({"id": entry.id, "photo_id": entry.photo_id, "n": n, "date": entry.date,
                       "amount_paisa": entry.amount_paisa, "type": entry.type, "note": entry.note,
                       "marker": {"x": entry.marker_x, "y": entry.marker_y}, "reading": reading})
