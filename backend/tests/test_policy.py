import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.engine.affordability import Policy
from app.models import PolicyVersion
from app.routers.policy import current_policy

BODY = {"bufferPct": 0.1, "capPct": 0.2, "capAbs": 1800.5, "minInstalment": 150, "maxInstalment": 4000,
        "maxWeeklyShift": 300, "tenorMinWeeks": 16, "tenorMaxWeeks": 40}


def test_defaults_when_nothing_stored(env):
    client, engine = env
    r = client.get("/policy")
    assert r.status_code == 200
    assert r.json() == {"version": "default-1", "createdAt": None, "bufferPct": 0.125, "capPct": 0.15,
                        "capAbs": None, "minInstalment": 100, "maxInstalment": 5000, "maxWeeklyShift": 500,
                        "tenorMinWeeks": 12, "tenorMaxWeeks": 52}
    with Session(engine) as s:
        assert current_policy(s) == Policy()


def test_put_appends_versions_and_get_returns_latest(env):
    client, engine = env
    r1 = client.put("/policy", json=BODY)
    assert r1.status_code == 200
    v1 = r1.json()
    assert v1["version"] == "v1" and v1["createdAt"] and v1["capAbs"] == 1800.5 and v1["minInstalment"] == 150
    with Session(engine) as s:
        row = s.scalars(select(PolicyVersion).where(PolicyVersion.version == "v1")).one()
        assert row.cap_abs_paisa == 180050 and row.min_instalment_paisa == 15000 and row.max_weekly_shift_paisa == 30000
        before = (row.id, row.buffer_pct, row.cap_pct, row.cap_abs_paisa, row.created_at)
    r2 = client.put("/policy", json={**BODY, "bufferPct": 0.2, "capAbs": None})
    assert r2.json()["version"] == "v2" and r2.json()["capAbs"] is None
    assert client.get("/policy").json() == r2.json()
    with Session(engine) as s:
        row = s.scalars(select(PolicyVersion).where(PolicyVersion.version == "v1")).one()
        assert before == (row.id, row.buffer_pct, row.cap_pct, row.cap_abs_paisa, row.created_at)
        assert s.query(PolicyVersion).count() == 2
        assert current_policy(s) == Policy(version="v2", buffer_pct=0.2, cap_pct=0.2, cap_abs_paisa=None)


@pytest.mark.parametrize("over", [
    {"bufferPct": -0.1}, {"capPct": 1.5}, {"bufferPct": 1.01}, {"capAbs": -1}, {"minInstalment": -1},
    {"maxWeeklyShift": -5}, {"tenorMinWeeks": 0}, {"tenorMaxWeeks": 0},
    {"minInstalment": 5000, "maxInstalment": 100},  # min > max
    {"tenorMinWeeks": 40, "tenorMaxWeeks": 12},
    {"minInstalment": 10.123},
])
def test_put_validation(env, over):
    client, engine = env
    r = client.put("/policy", json={**BODY, **over})
    assert r.status_code == 422 and r.json()["error"]["code"] == "VALIDATION_ERROR"
    with Session(engine) as s:
        assert s.query(PolicyVersion).count() == 0
