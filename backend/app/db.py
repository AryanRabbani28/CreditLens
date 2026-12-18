import os
from datetime import UTC, date, datetime, timedelta, timezone

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./creditlens.db")
for _prefix in ("postgres://", "postgresql://"):
    if DATABASE_URL.startswith(_prefix):
        DATABASE_URL = "postgresql+psycopg://" + DATABASE_URL[len(_prefix):]
        break

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(engine)

# Bangladesh is fixed UTC+6, no DST; avoids zoneinfo, which needs tzdata on Windows.
DHAKA = timezone(timedelta(hours=6))


def dhaka_today() -> date:
    return datetime.now(DHAKA).date()


def utc_now() -> datetime:
    """The current moment; a dependency so tests can move past an expiry."""
    return datetime.now(UTC)


def get_db():
    with SessionLocal() as session:
        yield session
