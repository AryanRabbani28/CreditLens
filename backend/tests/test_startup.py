from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, text

import app.db
from app.main import app as api
from app.models import Base


def test_startup_adds_missing_tables_and_keeps_existing_data(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'old.db'}")
    # an "old deploy": only the borrowers table exists, with a row in it
    Base.metadata.tables["borrowers"].create(engine)
    with engine.begin() as c:
        c.execute(text("INSERT INTO borrowers (id, name, occupation, area, status, last_updated, open_alerts, "
                       "lean_weeks_next4, synthetic) VALUES ('x', 'Test', 'Shop', 'Area', 'new', '2026-12-01', 0, 0, 1)"))
    monkeypatch.setattr(app.db, "engine", engine)

    with TestClient(api):  # entering the client runs the startup hook
        pass

    assert set(Base.metadata.tables) <= set(inspect(engine).get_table_names())
    with engine.connect() as c:
        assert c.execute(text("SELECT name FROM borrowers WHERE id = 'x'")).scalar_one() == "Test"
