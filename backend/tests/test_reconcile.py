from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.engine.evidence import statement_row_ref
from app.engine.reconcile import candidates, summary
from app.models import LedgerEntry, LedgerPhoto
from app.routers.assessment import load_transactions
from tests.test_schedule_api import rina


def tx(id, day, taka, direction="in", category="business_income"):
    return {"id": id, "date": date(2026, 12, day), "amount_paisa": taka * 100, "direction": direction,
            "category": category, "document_id": "doc-1", "page": 1, "row_index": day, "bbox": (1.0, 2.0, 3.0, 4.0)}


def entry(id, day, taka, type="income", note="চা বিক্রি"):
    return {"id": id, "photo_id": "photo-1", "n": day, "date": date(2026, 12, day), "amount_paisa": taka * 100,
            "type": type, "note": note, "marker": {"x": 0.1, "y": 0.2}}


# The fixture story (frontend/components/creditlens/fixtures.ts): bKash income 6,350, ledger income 5,000,
# one duplicate of 1,500 the officer confirms, reconciled 9,850.
TXS = [tx("t1", 1, 1500), tx("t2", 2, 2000), tx("t3", 3, 2850), tx("t4", 2, 450, direction="out", category="business_expense")]
LEDGER = [entry("l1", 1, 1200), entry("l2", 1, 1500, note="বিকাশে পেমেন্ট"), entry("l3", 2, 900), entry("l4", 3, 800),
          entry("l5", 4, 600), entry("l6", 4, 450, type="expense", note="দুধ")]


def test_fixture_story_reconciles_to_9850():
    found = candidates(LEDGER, TXS)
    dup = next(c for c in found if c["ledger_entry_id"] == "l2")
    s = summary(LEDGER, TXS, confirmed=[dup])
    assert (s["digital_income"], s["ledger_income"], s["confirmed_duplicates"], s["reconciled_income"]) == (
        635_000, 500_000, 150_000, 985_000)


def test_nothing_is_merged_until_the_officer_confirms():
    s = summary(LEDGER, TXS, confirmed=[])
    assert s["confirmed_duplicates"] == 0 and s["reconciled_income"] == 1_135_000


def test_candidate_needs_same_amount_and_direction_within_two_days():
    found = candidates(LEDGER, TXS)
    # the 450 expense on 4 Dec matches the 450 bKash payment two days earlier (both money out)
    assert {(c["ledger_entry_id"], c["transaction_id"]) for c in found} == {("l2", "t1"), ("l6", "t4")}
    assert candidates([entry("x", 5, 450, type="expense")], TXS) == []  # three days apart
    assert candidates([entry("x", 2, 450, type="income")], TXS) == []  # wrong direction


def test_candidate_carries_score_reasons_and_both_sources():
    c = candidates(LEDGER, TXS)[0]
    assert c["id"] == "l2:t1"
    assert c["score"] == 1.0  # same day, and the note says bKash
    assert [r["en"] for r in c["reasons"]] == [
        "Same amount (BDT 1,500)", "Same date", "Same direction (money in)", "Ledger note mentions bKash"]
    assert all(r["bn"] for r in c["reasons"])
    assert c["refs"] == [statement_row_ref(TXS[0]),
                         {"kind": "ledger_entry", "photoId": "photo-1", "entryId": "l2", "marker": {"x": 0.1, "y": 0.2}}]


def test_score_drops_with_days_apart():
    one = candidates([entry("a", 2, 1500)], TXS)[0]
    two = candidates([entry("b", 3, 1500)], TXS)[0]
    assert one["score"] > two["score"] > 0
    assert one["reasons"][1] == {"en": "Dates 1 day apart", "bn": "তারিখে ১ দিনের পার্থক্য"}


def test_ambiguous_entries_list_every_candidate_best_first():
    txs = [tx("a", 1, 500), tx("b", 3, 500)]
    found = candidates([entry("l", 1, 500)], txs)
    assert [c["transaction_id"] for c in found] == ["a", "b"]


def test_duplicate_outside_the_ledger_period_is_not_subtracted():
    # the bKash row sits outside the ledger's dates, so it was never in digital income: subtracting would undercount
    ledger = [entry("l", 3, 700)]
    txs = [tx("in-period", 3, 1000), tx("before", 1, 700)]
    dup = candidates(ledger, txs)[0]
    s = summary(ledger, txs, confirmed=[dup])
    assert s["digital_income"] == 100_000 and s["confirmed_duplicates"] == 0 and s["reconciled_income"] == 170_000


def test_a_row_confirmed_twice_counts_once():
    ledger = [entry("l1", 1, 500), entry("l2", 1, 500)]
    txs = [tx("t", 1, 500)]
    found = candidates(ledger, txs)
    assert summary(ledger, txs, confirmed=found)["confirmed_duplicates"] == 50_000


def test_summary_lines_are_traceable():
    dup = candidates(LEDGER, TXS)[0]
    s = summary(LEDGER, TXS, confirmed=[dup])
    assert len(s["digital_refs"]) == 3 and len(s["ledger_refs"]) == 5 and s["duplicate_refs"] == dup["refs"]
    assert (s["date_from"], s["date_to"]) == (date(2026, 12, 1), date(2026, 12, 4))


def test_empty_ledger_has_no_period():
    s = summary([], TXS, confirmed=[])
    assert s["date_from"] is None and s["digital_income"] == 0 and s["reconciled_income"] == 0


def test_rina_seed_gives_three_candidates(env):
    _, engine = rina(env), env[1]
    with Session(engine) as db:
        txs, _ = load_transactions(db, "rina")
        ledger = [{"id": e.id, "photo_id": e.photo_id, "n": e.n, "date": e.date, "amount_paisa": e.amount_paisa,
                   "type": e.type, "note": e.note, "marker": {"x": e.marker_x, "y": e.marker_y}}
                  for e in db.scalars(select(LedgerEntry).join(LedgerPhoto))]
    found = candidates(ledger, txs)
    assert len(found) == 3
    assert any(c["reasons"][1]["en"] == "Dates 1 day apart" for c in found)
