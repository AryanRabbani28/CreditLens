from datetime import UTC, date, datetime

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.models import Base, Borrower, Consent, Document, StatementPage, Transaction

NOW = datetime(2026, 12, 11, 12, 0, tzinfo=UTC)


def make_engine():
    engine = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    return engine


def make_txn(**overrides):
    fields = {
        "id": "t1", "document_id": "d1", "page": 1, "row_index": 0,
        "bbox_x0": 10.0, "bbox_top": 20.0, "bbox_x1": 300.0, "bbox_bottom": 32.0,
        "date": date(2026, 12, 1), "description": "Cash In", "amount_paisa": 150000, "direction": "in",
    }
    return Transaction(**{**fields, **overrides})


def test_full_chain_round_trip():
    engine = make_engine()
    with Session(engine) as s:
        s.add_all([
            Borrower(
                id="b1", name="Test", occupation="x", area="y", status="new",
                last_updated=date(2026, 12, 1), open_alerts=0, next_instalment_date=None,
                next_instalment_amount=None, lean_weeks_next4=0, synthetic=True,
            ),
            Consent(id="c1", borrower_id="b1", scope="statements", given_by="borrower", given_at=NOW),
            Document(id="d1", borrower_id="b1", kind="bkash_pdf", uploaded_at=NOW, page_count=1, sha256="ab"),
            StatementPage(document_id="d1", page=1, width_pt=595.0, height_pt=842.0, pii_boxes=[[1, 2, 3, 4]], png_raw=b"a", png_masked=b"b"),
            make_txn(),
        ])
        s.commit()
        t = s.scalars(select(Transaction)).one()
        assert (t.bbox_x0, t.bbox_top, t.bbox_x1, t.bbox_bottom) == (10.0, 20.0, 300.0, 32.0)
        assert t.amount_paisa == 150000
        assert t.provenance == "observed"
        assert t.flags == [] and t.fee_paisa == 0 and t.time is None
        page = s.scalars(select(StatementPage)).one()
        assert page.pii_boxes == [[1, 2, 3, 4]] and (page.png_raw, page.png_masked) == (b"a", b"b")
        assert s.scalars(select(Consent)).one().revoked_at is None


@pytest.mark.parametrize("bad", [{"direction": "sideways"}, {"provenance": "guessed"}, {"amount_paisa": 0}, {"fee_paisa": 5}])
def test_check_constraints_reject_bad_values(bad):
    with Session(make_engine()) as s:
        s.add(make_txn(**bad))
        with pytest.raises(IntegrityError):
            s.commit()


def test_duplicate_row_position_rejected():
    with Session(make_engine()) as s:
        s.add_all([make_txn(id="t1"), make_txn(id="t2")])
        with pytest.raises(IntegrityError):
            s.commit()


def test_duplicate_document_hash_per_borrower_rejected():
    with Session(make_engine()) as s:
        s.add_all([
            Document(id=i, borrower_id="b1", kind="bkash_pdf", uploaded_at=NOW, page_count=1, sha256="ab")
            for i in ("d1", "d2")
        ])
        with pytest.raises(IntegrityError):
            s.commit()


def test_drop_all_then_create_all():
    engine = make_engine()
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
