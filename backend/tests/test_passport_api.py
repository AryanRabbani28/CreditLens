from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import utc_now
from app.main import app
from app.models import PassportShare, PassportView
from tests.test_schedule_api import rina

FIELDS = ["income", "lean", "obligations", "history"]


def create(client, fields=FIELDS, expires_in="7d", borrower="rina"):
    return client.post(f"/borrowers/{borrower}/passport/shares", json={"fields": fields, "expiresIn": expires_in})


def view(client, token):
    return client.post("/p/view", json={"token": token})


def test_create_returns_the_token_once_and_stores_only_its_hash(env):
    client = rina(env)
    r = create(client)
    assert r.status_code == 201
    share = r.json()
    token = share["token"]
    assert len(token) >= 22 and share["status"] == "active" and share["views"] == 0 and share["accessLog"] == []
    assert share["fields"] == FIELDS and share["revokedAt"] is None
    created, expires = datetime.fromisoformat(share["createdAt"]), datetime.fromisoformat(share["expiresAt"])
    assert expires - created == timedelta(days=7)
    listed = client.get("/borrowers/rina/passport/shares").json()
    assert [s["id"] for s in listed] == [share["id"]] and "token" not in listed[0]
    # read back from the database, times still carry their UTC offset (SQLite drops it); browsers show Dhaka time
    assert datetime.fromisoformat(listed[0]["expiresAt"]) == expires and listed[0]["expiresAt"].endswith("Z")
    with Session(env[1]) as s:
        row = s.get(PassportShare, share["id"])
        assert row.token_hash != token and token not in str(row.__dict__)


def test_a_view_shows_only_the_chosen_figures_and_is_logged(env):
    client = rina(env)
    token = create(client, fields=["lean", "income"]).json()["token"]
    r = view(client, token)
    assert r.status_code == 200
    body = r.json()
    assert [f["id"] for f in body["figures"]] == ["income", "lean"]
    income = body["figures"][0]
    assert income["provenance"] == "observed" and income["unit"] == "BDT" and income["value"] > 0 and income["of"] > 0
    assert body["synthetic"] is True and body["asOf"] and body["expiresAt"].endswith("Z")
    text = r.text.lower()
    assert "rina" not in text and "0100" not in text and "refs" not in text  # no name, phone, account or rows
    shares = client.get("/borrowers/rina/passport/shares").json()
    assert shares[0]["views"] == 1 and len(shares[0]["accessLog"]) == 1


def test_identity_is_shared_only_when_chosen(env):
    client = rina(env)
    token = create(client, fields=["identity"]).json()["token"]
    ident = view(client, token).json()["figures"][0]
    assert ident["id"] == "identity" and ident["name"] and ident["area"] and ident["provenance"] == "declared"


def test_revoke_stops_the_next_view_and_keeps_the_first_revoke_time(env):
    client = rina(env)
    share = create(client).json()
    assert view(client, share["token"]).status_code == 200
    r = client.delete(f"/passport/shares/{share['id']}")
    assert r.status_code == 200 and r.json()["status"] == "revoked"
    first = r.json()["revokedAt"]
    assert client.delete(f"/passport/shares/{share['id']}").json()["revokedAt"] == first
    r = view(client, share["token"])
    assert r.status_code == 410 and r.json()["error"]["code"] == "PASSPORT_REVOKED"
    assert client.get("/borrowers/rina/passport/shares").json()[0]["views"] == 1  # refused views are not logged


def test_expired_links_stop_working(env):
    client = rina(env)
    token = create(client, expires_in="24h").json()["token"]
    app.dependency_overrides[utc_now] = lambda: datetime.now(UTC) + timedelta(hours=24, seconds=1)
    r = view(client, token)
    assert r.status_code == 410 and r.json()["error"]["code"] == "PASSPORT_EXPIRED"
    assert client.get("/borrowers/rina/passport/shares").json()[0]["status"] == "expired"


def test_unknown_or_malformed_tokens_are_not_found(env):
    client = rina(env)
    create(client)
    for token in ["nope", "x" * 40]:
        r = view(client, token)
        assert r.status_code == 404 and r.json()["error"]["code"] == "PASSPORT_NOT_FOUND"
    assert view(client, "x" * 65).status_code == 422  # longer than any token: refused before hashing
    with Session(env[1]) as s:
        assert s.scalars(select(PassportView)).all() == []


def test_withdrawn_statement_consent_stops_the_passport(env):
    client = rina(env)
    token = create(client).json()["token"]
    assert client.delete("/borrowers/rina/consent/statements").status_code == 204
    r = view(client, token)
    assert r.status_code == 403 and r.json()["error"]["code"] == "CONSENT_WITHDRAWN"


def test_validation(env):
    client = rina(env)
    for body in [{"fields": [], "expiresIn": "7d"}, {"fields": ["phone"], "expiresIn": "7d"},
                 {"fields": ["income", "income"], "expiresIn": "7d"}, {"fields": ["income"], "expiresIn": "1y"}]:
        r = client.post("/borrowers/rina/passport/shares", json=body)
        assert r.status_code == 422 and r.json()["error"]["code"] == "VALIDATION_ERROR", body
    assert create(client, borrower="nobody").status_code == 404
    r = client.delete("/passport/shares/nope")
    assert r.status_code == 404 and r.json()["error"]["code"] == "SHARE_NOT_FOUND"


def test_demo_reset_clears_shares(env):
    client = rina(env)
    create(client)
    from app.demo_data import reset

    with Session(env[1]) as s:
        reset(s, datetime.now(UTC).date())
        assert s.scalars(select(PassportShare)).all() == []
