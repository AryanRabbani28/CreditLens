from fastapi.testclient import TestClient

from app.errors import ApiError
from app.main import app


@app.get("/_t/api-error")
def _raise_api_error():
    raise ApiError(409, "CONFLICT", "Nope.", {"a": 1})


@app.get("/_t/boom")
def _boom():
    raise RuntimeError("sec" + "ret")  # source line must not contain the literal


@app.get("/_t/item/{n}")
def _item(n: int):
    return n


client = TestClient(app, raise_server_exceptions=False)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200 and r.json() == {"status": "ok"}


def test_unknown_route():
    r = client.get("/nope")
    err = r.json()["error"]
    assert r.status_code == 404 and err["code"] == "NOT_FOUND"
    assert err["message"] and err["details"] == {}


def test_method_not_allowed():
    r = client.post("/health")
    assert r.status_code == 405 and r.json()["error"]["code"] == "METHOD_NOT_ALLOWED"


def test_api_error():
    r = client.get("/_t/api-error")
    assert r.status_code == 409
    assert r.json() == {"error": {"code": "CONFLICT", "message": "Nope.", "details": {"a": 1}}}


def test_validation_error_hides_input():
    r = client.get("/_t/item/abc")
    err = r.json()["error"]
    assert r.status_code == 422 and err["code"] == "VALIDATION_ERROR"
    assert err["details"]["errors"] and "input" not in err["details"]["errors"][0]
    assert "abc" not in r.text.replace("int_parsing", "")


def test_unhandled_error(caplog):
    r = client.get("/_t/boom", headers={"Origin": "http://localhost:3000"})
    assert r.status_code == 500 and r.json()["error"]["code"] == "INTERNAL_ERROR"
    assert "secret" not in r.text
    assert r.headers["access-control-allow-origin"] == "http://localhost:3000"
    assert "secret" not in caplog.text and "RuntimeError" in caplog.text


def test_cors_preflight():
    r = client.options(
        "/health",
        headers={"Origin": "http://localhost:3000", "Access-Control-Request-Method": "GET"},
    )
    assert r.headers["access-control-allow-origin"] == "http://localhost:3000"
