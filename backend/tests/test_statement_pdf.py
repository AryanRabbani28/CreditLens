import csv
import io
import re
from datetime import date, datetime, timedelta
from itertools import pairwise
from pathlib import Path

from pypdf import PdfReader

from app.engine.statement_pdf import ground_truth, render_statement, statement_rows
from app.engine.synth import demo_profiles, plan_weeks, to_transactions

START = date(2026, 6, 15)  # a Monday
FIXTURES = Path(__file__).parent / "fixtures"
EVAL_COLUMNS = [
    "doc_id", "page", "row", "date", "description",
    "amount", "direction", "true_category", "duplicate_of",
]  # fmt: skip


def _txs(borrower="rina", weeks=4):
    p = next(p for p in demo_profiles() if p.borrower_id == borrower)
    return to_transactions(p, plan_weeks(p, START, weeks, 1), 1)


def _rows(borrower="rina", weeks=4, seed=7):
    return statement_rows(_txs(borrower, weeks), seed)


def _render(rows, password=None):
    period = (rows[0].when.date(), rows[-1].when.date())
    issued = datetime.combine(period[1] + timedelta(days=1), datetime.min.time())
    return render_statement(
        rows, name="RINA SYNTHETIC", account="01000000001", period=period, issued=issued, password=password
    )


def test_one_row_per_transaction_sorted_by_when():
    txs, rows = _txs(), _rows()
    assert len(rows) == len(txs)
    assert sorted((t["amount_paisa"], t["direction"], t["category"]) for t in txs) == sorted(
        (r.amount_paisa, r.direction, r.category) for r in rows
    )
    assert [r.when for r in rows] == sorted(r.when for r in rows)
    assert all(r.when.date().isoformat() == t["date"] for r, t in zip(rows, sorted(txs, key=lambda t: t["date"])))


def test_times_are_between_6_and_23():
    assert all(6 <= r.when.hour < 23 for r in _rows())


def test_running_balance_chains_and_never_negative():
    rows = _rows()
    first = rows[0]
    prev = first.balance_paisa + (first.amount_paisa if first.direction == "out" else -first.amount_paisa) - first.fee_paisa
    opening = prev
    for r in rows:
        signed = r.amount_paisa if r.direction == "in" else -r.amount_paisa
        assert r.balance_paisa == prev + signed + r.fee_paisa
        assert r.balance_paisa >= 0
        prev = r.balance_paisa
    total_in = sum(r.amount_paisa for r in rows if r.direction == "in")
    total_out = sum(r.amount_paisa for r in rows if r.direction == "out")
    assert prev == opening + total_in - total_out + sum(r.fee_paisa for r in rows)


def test_fee_only_on_send_money_out():
    for r in _rows("moriom", 16):
        expected = -500 if (r.type == "Send Money" and r.direction == "out") else 0
        assert r.fee_paisa == expected


def test_phone_numbers_use_unallocated_prefix():
    for r in _rows("moriom", 16):
        for number in re.findall(r"\d{11}", r.details):
            assert number.startswith("010")


def test_trx_ids_are_unique_and_well_formed():
    ids = [re.search(r"TRX ID: (\S+)", r.details).group(1) for r in _rows("moriom", 16)]
    assert all(re.fullmatch(r"[A-Z0-9]{10}", i) for i in ids)
    assert len(set(ids)) == len(ids)


def test_statement_rows_is_deterministic():
    assert _rows() == _rows()
    assert _rows(seed=1) != _rows(seed=2)


def test_render_returns_pdf_and_layout_per_row():
    rows = _rows()
    pdf, layout = _render(rows)
    assert pdf.startswith(b"%PDF")
    assert len(layout) == len(rows)
    assert layout[0] == (1, 0)
    for (pa, ra), (pb, rb) in pairwise(layout):
        assert (pb, rb) in {(pa, ra + 1), (pa + 1, 0)}
    assert len(PdfReader(io.BytesIO(pdf)).pages) >= layout[-1][0]


def test_sixteen_weeks_make_at_least_three_pages():
    pdf, _ = _render(_rows("moriom", 16))
    assert len(PdfReader(io.BytesIO(pdf)).pages) >= 3


def test_password_uses_40_bit_rc4():
    pdf, _ = _render(_rows(), password="01000000001")
    reader = PdfReader(io.BytesIO(pdf))
    assert reader.is_encrypted
    enc = reader.trailer["/Encrypt"]
    assert (enc["/V"], enc["/R"]) == (1, 2)
    assert not reader.decrypt("")
    assert reader.decrypt("01000000001")
    assert len(reader.pages) >= 2


def test_unencrypted_render_is_not_encrypted():
    pdf, _ = _render(_rows())
    assert not PdfReader(io.BytesIO(pdf)).is_encrypted


def test_metadata_says_synthetic():
    pdf, _ = _render(_rows(), password="pw")
    reader = PdfReader(io.BytesIO(pdf))
    reader.decrypt("pw")
    assert "CreditLens synthetic" in reader.metadata.creator
    assert "CreditLens synthetic" in reader.metadata.producer


def test_every_page_carries_banner():
    pdf, _ = _render(_rows("moriom", 16))
    for page in PdfReader(io.BytesIO(pdf)).pages:
        assert "SYNTHETIC TEST DATA - not a real bKash statement" in page.extract_text()


def test_same_input_gives_identical_bytes():
    rows = _rows()
    assert _render(rows, "pw")[0] == _render(rows, "pw")[0]


def test_ground_truth_has_eval_columns_and_values():
    rows = _rows()
    _, layout = _render(rows)
    gt = ground_truth("doc-1", rows, layout)
    assert len(gt) == len(rows)
    assert all(list(g) == EVAL_COLUMNS for g in gt)
    g, r = gt[0], rows[0]
    assert (g["doc_id"], g["page"], g["row"]) == ("doc-1", 1, 0)
    assert g["description"] == f"{r.type} | {r.details}"
    assert g["amount"] == f"{r.amount_paisa // 100}.{r.amount_paisa % 100:02d}"
    assert g["duplicate_of"] == ""


def test_committed_fixtures_match_regeneration():
    from tests.fixtures.make_statements import build

    for name, (pdf, truth) in build().items():
        buf = io.StringIO()
        w = csv.DictWriter(buf, EVAL_COLUMNS, lineterminator="\n")
        w.writeheader()
        w.writerows(truth)
        assert (FIXTURES / f"{name}.csv").read_text(encoding="utf-8") == buf.getvalue()
        assert (FIXTURES / f"{name}.pdf").read_bytes() == pdf
