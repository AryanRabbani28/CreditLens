import io

import numpy as np
import pytest
from PIL import Image, ImageDraw
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import digit_model
from app.main import app
from app.models import LedgerEntry, LedgerEntryReading
from tests.test_schedule_api import rina


def ledger_jpeg(gps=False) -> bytes:
    """A photographed page: three dark 'digits' near the top left, written on light paper."""
    img = Image.new("RGB", (600, 400), (235, 228, 210))
    d = ImageDraw.Draw(img)
    for x in (40, 90, 140):
        d.rectangle((x, 40, x + 30, 110), fill=(20, 20, 60))
    exif = Image.Exif()
    if gps:
        exif[0x8825] = {1: "N", 2: (23.0, 48.0, 0.0)}  # GPS block: where the photo was taken
        exif[0x010F] = "PhoneMaker"
    buf = io.BytesIO()
    img.save(buf, "JPEG", exif=exif)
    return buf.getvalue()


@pytest.fixture
def client(env):
    c = rina(env)

    def classify(batch):
        out = np.full((len(batch), 10), 0.01, dtype=np.float32)
        for i, d in enumerate([6, 3, 5][: len(batch)]):
            out[i, d] = 0.91
        return out

    app.dependency_overrides[digit_model.get_reader] = lambda: digit_model.Reader(
        classify, {"name": "bangla_digits", "test_accuracy": 0.97})
    return c


def upload(client, data=None, borrower="rina", name="page.jpg", kind="image/jpeg"):
    return client.post(f"/borrowers/{borrower}/ledger/photos", files={"file": (name, data or ledger_jpeg(), kind)})


def test_upload_needs_ledger_consent(client):
    r = upload(client, borrower="ayesha")
    assert r.status_code == 403 and r.json()["error"]["code"] == "CONSENT_REQUIRED"


def test_uploaded_photo_is_listed_and_served_without_location_data(client):
    r = upload(client, ledger_jpeg(gps=True))
    assert r.status_code == 201
    photo = r.json()
    assert photo["synthetic"] is False and photo["width"] == 600 and photo["height"] == 400
    assert photo["url"] == f"/ledger/photos/{photo['id']}/image"
    assert photo["id"] in [p["id"] for p in client.get("/borrowers/rina/ledger").json()["photos"]]

    img = client.get(photo["url"])
    assert img.status_code == 200 and img.headers["content-type"] == "image/jpeg"
    assert img.headers["cache-control"] == "no-store"
    assert len(Image.open(io.BytesIO(img.content)).getexif()) == 0  # no GPS, no phone model


def test_upload_rejects_non_images_and_huge_files(client):
    r = upload(client, b"%PDF-1.7 not a photo", name="x.pdf", kind="application/pdf")
    assert r.status_code == 415 and r.json()["error"]["code"] == "UNSUPPORTED_FILE"
    r = upload(client, b"\xff" * (10 * 1024 * 1024 + 1))
    assert r.status_code == 413 and r.json()["error"]["code"] == "FILE_TOO_LARGE"


def test_reading_a_box_returns_digits_and_saves_nothing(client, env):
    photo = upload(client).json()
    r = client.post(f"/ledger/photos/{photo['id']}/read", json={"box": [0.05, 0.05, 0.35, 0.35]})
    assert r.status_code == 200
    body = r.json()
    assert body["text"] == "635" and body["value"] == 635
    assert body["confidence"] == pytest.approx(0.91 / (0.91 + 0.09), abs=0.001)
    assert [d["digit"] for d in body["digits"]] == [6, 3, 5]
    assert body["model"] == {"name": "bangla_digits", "testAccuracy": 0.97}
    with Session(env[1]) as s:
        assert s.scalars(select(LedgerEntry).where(LedgerEntry.photo_id == photo["id"])).all() == []


def test_reading_uses_the_whole_amount_model_when_installed(client, env):
    def recognise(box):
        out = np.full((8, 11), 0.01, dtype=np.float32)
        for t, label in enumerate([10, 1, 10, 5, 10, 0, 10, 0]):  # 10 = CTC blank
            out[t, label] = 0.9
        return out

    app.dependency_overrides[digit_model.get_reader] = lambda: digit_model.Reader(
        lambda b: pytest.fail("the digit model must not run"), {"name": "bangla_digits", "test_accuracy": 0.97},
        recognise, {"name": "bangla_amounts", "test_exact": 0.93})
    photo = upload(client).json()
    body = client.post(f"/ledger/photos/{photo['id']}/read", json={"box": [0.05, 0.05, 0.35, 0.35]}).json()
    assert body["text"] == "1500" and body["value"] == 1500
    assert [d["digit"] for d in body["digits"]] == [1, 5, 0, 0]
    assert body["model"] == {"name": "bangla_amounts", "testAccuracy": 0.93}


@pytest.mark.parametrize("box", [[0.5, 0.1, 0.4, 0.3], [0.1, 0.1, 0.11, 0.3], [-0.1, 0, 0.5, 0.5], [0, 0, 1]])
def test_reading_rejects_a_bad_box(client, box):
    photo = upload(client).json()
    r = client.post(f"/ledger/photos/{photo['id']}/read", json={"box": box})
    assert r.status_code == 422


def test_unknown_photo_is_404(client):
    assert client.post("/ledger/photos/nope/read", json={"box": [0, 0, 0.5, 0.5]}).status_code == 404
    assert client.get("/ledger/photos/nope/image").status_code == 404


def test_confirmed_entry_is_declared_and_keeps_what_the_model_read(client, env):
    photo = upload(client).json()
    r = client.post(f"/ledger/photos/{photo['id']}/entries", json={
        "date": "2026-12-14", "amount": 6350, "type": "income", "note": "\u09ac\u09bf\u0995\u09cd\u09b0\u09bf",
        "box": [0.05, 0.05, 0.35, 0.35], "reading": {"text": "6850", "confidence": 0.62}})
    assert r.status_code == 201
    entry = r.json()
    assert entry["provenance"] == "declared" and entry["amount"] == 6350 and entry["n"] == 1
    assert entry["marker"] == {"x": 0.2, "y": 0.2}
    assert entry["reading"] == {"text": "6850", "confidence": 0.62, "model": "bangla_digits"}

    listed = [e for e in client.get("/borrowers/rina/ledger").json()["entries"] if e["photoId"] == photo["id"]]
    assert listed == [entry]
    with Session(env[1]) as s:
        assert s.get(LedgerEntryReading, entry["id"]).model_text == "6850"


def test_entry_keeps_the_model_that_read_the_amount(client):
    photo = upload(client).json()
    body = {"date": "2026-12-14", "amount": 1500, "type": "income", "box": [0.1, 0.1, 0.3, 0.2]}
    r = client.post(f"/ledger/photos/{photo['id']}/entries", json={
        **body, "reading": {"text": "1500", "confidence": 0.9, "model": "bangla_amounts"}})
    assert r.status_code == 201 and r.json()["reading"]["model"] == "bangla_amounts"
    r = client.post(f"/ledger/photos/{photo['id']}/entries", json={
        **body, "reading": {"text": "1500", "confidence": 0.9, "model": "other"}})
    assert r.status_code == 422


def test_entry_typed_by_hand_has_no_reading(client):
    photo = upload(client).json()
    r = client.post(f"/ledger/photos/{photo['id']}/entries", json={
        "date": "2026-12-14", "amount": 500, "type": "expense", "box": [0.1, 0.1, 0.3, 0.2]})
    assert r.status_code == 201 and r.json()["reading"] is None and r.json()["n"] == 1


def test_reading_says_so_when_the_model_file_is_missing(env, monkeypatch, tmp_path):
    client = rina(env)
    photo = upload(client).json()
    monkeypatch.setattr(digit_model, "MODELS", tmp_path)
    digit_model._load.cache_clear()
    r = client.post(f"/ledger/photos/{photo['id']}/read", json={"box": [0.05, 0.05, 0.35, 0.35]})
    digit_model._load.cache_clear()
    assert r.status_code == 503 and r.json()["error"]["code"] == "MODEL_UNAVAILABLE"
