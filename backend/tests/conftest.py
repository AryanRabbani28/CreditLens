from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db import dhaka_today, get_db
from app.main import app
from seed import run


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
