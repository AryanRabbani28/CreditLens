from datetime import date, timedelta

from app.engine.alerts import stale_records
from app.engine.evidence import statement_row_ref

TODAY = date(2026, 12, 17)


def tx(days_old, page=1, row_index=0):
    return {"date": TODAY - timedelta(days=days_old), "document_id": "doc-1", "page": page,
            "row_index": row_index, "bbox": (1.0, 2.0, 3.0, 4.0)}


def test_no_transactions():
    assert stale_records([], TODAY) is None


def test_exactly_max_age_is_not_stale():
    assert stale_records([tx(14)], TODAY) is None


def test_one_day_over_alerts():
    row = tx(15)
    alert = stale_records([tx(30), row], TODAY)
    assert alert == {
        "type": "stale_records", "triggered_at": "2026-12-17", "age_days": 15,
        "rule": "Records last updated 15 days ago. Stale records cannot support a current health assessment.",
        "refs": [statement_row_ref(row)]}


def test_latest_row_wins_ties_by_page_then_row_index_in_any_order():
    rows = [tx(20, page=2, row_index=5), tx(20, page=3, row_index=1), tx(20, page=3, row_index=4), tx(25, page=9)]
    for ordered in (rows, rows[::-1], [rows[2], rows[3], rows[0], rows[1]]):
        assert stale_records(ordered, TODAY)["refs"] == [statement_row_ref(rows[2])]


def test_custom_max_age_days():
    assert stale_records([tx(5)], TODAY, max_age_days=5) is None
    assert stale_records([tx(6)], TODAY, max_age_days=5)["age_days"] == 6
