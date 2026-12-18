from datetime import UTC, date, datetime, timedelta

from app.engine.passport import hash_token, new_token, passport_figures, share_status

NOW = datetime(2026, 12, 18, 12, 0, tzinfo=UTC)
MON = date(2026, 11, 2)  # a Monday


def tx(day, amount_taka, category, direction):
    return {"date": MON + timedelta(days=day), "amount_paisa": amount_taka * 100, "category": category,
            "direction": direction, "description": "x", "document_id": "d", "page": 1, "row_index": day, "bbox": (0, 0, 1, 1)}


# two complete weeks: income 10,000 then 6,000; an instalment only in week 1
TXS = [
    tx(0, 4000, "business_income", "in"), tx(2, 6000, "business_income", "in"), tx(1, 1500, "loan_repayment", "out"),
    tx(7, 6000, "business_income", "in"), tx(13, 300, "household_expense", "out"),
]
BORROWER = {"name": "Rina Akter", "area": "Mirpur"}


def by_id(figures):
    return {f["id"]: f for f in figures}


def test_tokens_are_long_random_and_stored_only_as_a_hash():
    a, b = new_token(), new_token()
    assert a != b and len(a) >= 22 and all(c.isalnum() or c in "-_" for c in a)  # 128 bits, URL-safe
    assert hash_token(a) == hash_token(a) and len(hash_token(a)) == 64 and hash_token(a) != a


def test_share_status_revoked_wins_then_expiry():
    later, earlier = NOW + timedelta(hours=1), NOW - timedelta(hours=1)
    assert share_status(later, None, NOW) == "active"
    assert share_status(NOW, None, NOW) == "expired"  # the expiry moment itself is expired
    assert share_status(earlier, earlier, NOW) == "revoked"
    assert share_status(later.replace(tzinfo=None), None, NOW) == "active"  # SQLite hands back naive UTC


def test_figures_by_hand_in_the_order_of_the_fields():
    decl = {"id": "o1", "kind": "obligation", "amount": 120_000, "frequency": "weekly"}
    out = passport_figures(TXS, [decl], BORROWER, ["history", "income", "lean", "obligations"])
    assert [f["id"] for f in out] == ["income", "lean", "obligations", "history"]
    f = by_id(out)
    assert f["income"] == {"id": "income", "value": 800_000, "unit": "BDT", "of": 2, "provenance": "observed"}
    # lean = under 80% of the median week (8,000): the 6,000 week
    assert f["lean"] == {"id": "lean", "value": 1, "unit": "weeks", "of": 2, "provenance": "inferred"}
    assert f["obligations"] == {"id": "obligations", "value": 120_000, "unit": "BDT", "of": None, "provenance": "declared"}
    assert f["history"] == {"id": "history", "value": 1, "unit": "weeks", "of": 2, "provenance": "observed"}
    assert "identity" not in f


def test_obligations_fall_back_to_observed_payments_then_none_recorded():
    f = by_id(passport_figures(TXS, [], BORROWER, ["obligations"]))
    assert f["obligations"]["provenance"] == "observed" and f["obligations"]["value"] == 75_000  # 1,500 over 2 weeks
    none = by_id(passport_figures(TXS[:2], [], BORROWER, ["obligations"]))
    assert none["obligations"] == {"id": "obligations", "value": 0, "unit": "BDT", "of": None, "provenance": "inferred"}


def test_identity_only_when_chosen_and_no_records_means_no_numbers():
    f = by_id(passport_figures([], [], BORROWER, ["identity", "income", "history"]))
    assert f["identity"] == {"id": "identity", "name": "Rina Akter", "area": "Mirpur", "provenance": "declared"}
    assert f["income"]["value"] is None and f["history"]["value"] is None and f["income"]["of"] == 0
