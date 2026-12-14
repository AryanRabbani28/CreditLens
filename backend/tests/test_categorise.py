import csv
from pathlib import Path

import pytest

from app.engine import statement_pdf
from app.engine.categories import CATEGORIES
from app.engine.categorise import categorise
from eval.metrics import macro_f1

FIXTURES = sorted((Path(__file__).parent / "fixtures").glob("synthetic_statement_*.csv"))


def _rows():
    return [r for f in FIXTURES for r in csv.DictReader(f.open(encoding="utf-8"))]


@pytest.mark.parametrize(
    "desc, direction, category, confidence",
    [
        ("Cash In | Agent 01700000000 / TRX ID: A1", "in", "cash_in", 0.95),
        ("Cash Out | Agent 01700000000 / TRX ID: A1", "out", "cash_out", 0.95),
        ("Payment | UDAYAN SAMITY / TRX ID: A1", "out", "loan_repayment", 0.85),
        ("Bank to bKash | KISTI LOAN / TRX ID: A1", "in", "loan_disbursement", 0.85),
        ("Mobile Recharge | 01700000000 / TRX ID: A1", "out", "household_expense", 0.85),
        ("Remittance Received | TRX ID: A1", "in", "transfer_in", 0.9),
        ("Government Incentive Received | TRX ID: A1", "in", "transfer_in", 0.8),
        ("Bank to bKash | TRX ID: A1", "in", "loan_disbursement", 0.4),
        ("MFS Transfer (NPSB) | TRX ID: A1", "in", "transfer_in", 0.6),
        ("MFS Transfer (NPSB) | TRX ID: A1", "out", "transfer_out", 0.6),
        ("Payment | RUMA PHARMACY / TRX ID: A1", "out", "household_expense", 0.75),
        ("Bangla QR Payment | KALAM HARDWARE / TRX ID: A1", "out", "business_expense", 0.75),
        ("Payment | RUMA CLINIC AGRO / TRX ID: A1", "out", "household_expense", 0.75),
        ("Payment | FOO BAR STORE / TRX ID: A1", "out", "household_expense", 0.4),
        ("Payment | FOO BAR STORE / TRX ID: A1", "in", "business_income", 0.5),
        ("Bangla QR Payment | FOO BAR STORE / TRX ID: A1", "in", "business_income", 0.5),
        ("Send Money | 01700000000 / TRX ID: A1", "in", "business_income", 0.6),
        ("Send Money | 01700000000 / TRX ID: A1", "out", "transfer_out", 0.5),
        ("Something Else | TRX ID: A1", "in", "other", 0.2),
    ],
)
def test_rules(desc, direction, category, confidence):
    r = categorise(desc, direction)
    assert (r["category"], r["confidence"]) == (category, confidence)
    assert r["reason"]


def test_asa_inside_word_is_not_a_lender():
    assert categorise("Payment | BASAR KITCHEN / TRX ID: A1", "out")["category"] == "household_expense"
    assert categorise("Payment | BASAR KITCHEN / TRX ID: A1", "out")["confidence"] == 0.4


def test_fixture_rows_are_well_formed():
    for r in _rows():
        out = categorise(r["description"], r["direction"])
        assert out["category"] in CATEGORIES
        assert 0 <= out["confidence"] <= 1
        assert out["reason"]


def test_no_synthetic_merchant_names_in_source():
    src = (Path(__file__).parent.parent / "app/engine/categorise.py").read_text(encoding="utf-8").lower()
    assert not [n for n in statement_pdf.SUPPLIERS + statement_pdf.SHOPS if n.lower() in src]


def test_synthetic_macro_f1_floor():
    rows = _rows()
    pred = [categorise(r["description"], r["direction"])["category"] for r in rows]
    assert macro_f1([r["true_category"] for r in rows], pred) >= 0.6
