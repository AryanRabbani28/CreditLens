from datetime import date

from sqlalchemy import CheckConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Borrower(Base):
    __tablename__ = "borrowers"
    __table_args__ = (
        CheckConstraint(
            "status IN ('healthy', 'watch', 'alert', 'stale', 'insufficient_evidence', 'new')",
            name="ck_borrowers_status",
        ),
    )

    id: Mapped[str] = mapped_column(primary_key=True)
    name: Mapped[str]
    occupation: Mapped[str]
    area: Mapped[str]
    status: Mapped[str]
    last_updated: Mapped[date]
    open_alerts: Mapped[int]
    next_instalment_date: Mapped[date | None]
    next_instalment_amount: Mapped[int | None]  # whole taka
    lean_weeks_next4: Mapped[int]
    synthetic: Mapped[bool]
