import csv
import io
import os
from dataclasses import asdict, replace
from datetime import date, datetime
from itertools import pairwise
from pathlib import Path

import pytest
from reportlab.pdfgen.canvas import Canvas

from app.engine import parser
from app.engine.parser import (
    PAGE_RE,
    ParseError,
    _col,
    _group_rows,
    _line_top,
    balance_flags,
    parse_pdf,
)
from app.engine.statement_pdf import render_statement, statement_rows
from app.engine.synth import demo_profiles, plan_weeks, to_transactions


def row(amount, direction, balance, fee=0):
    return {"amount_paisa": amount, "direction": direction, "fee_paisa": fee, "balance_paisa": balance}


CLEAN = [
    row(1000, "in", 5000),
    row(300, "out", 4700),
    row(200, "out", 4000, fee=-500),
    row(900, "in", 4900),
    row(100, "out", 4800),
]


def shifted(rows, start, by):
    return [r | {"balance_paisa": r["balance_paisa"] + by} if i >= start else r for i, r in enumerate(rows)]


def test_clean_chain_has_no_flags():
    assert balance_flags(CLEAN) == set()


def test_one_misprint_flags_only_that_row():
    rows = list(CLEAN)
    rows[2] = rows[2] | {"balance_paisa": 4100}
    assert balance_flags(rows) == {2}


def test_real_jump_flags_only_where_it_starts():
    assert balance_flags(shifted(CLEAN, 2, 700)) == {2}


def test_misprint_on_last_row():
    rows = list(CLEAN)
    rows[-1] = rows[-1] | {"balance_paisa": 1}
    assert balance_flags(rows) == {4}


def test_two_consecutive_misprints_in_the_middle():
    rows = CLEAN + [row(100, "in", 4900)]
    rows[2] = rows[2] | {"balance_paisa": 1}
    rows[3] = rows[3] | {"balance_paisa": 2}
    assert balance_flags(rows) == {2, 3}


def test_misprint_on_first_row():
    rows = list(CLEAN)
    rows[0] = rows[0] | {"balance_paisa": 9999}
    assert balance_flags(rows) == {0}


def test_empty_and_single_row():
    assert balance_flags([]) == set()
    assert balance_flags(CLEAN[:1]) == set()


def test_fee_is_part_of_the_delta():
    rows = [row(1000, "in", 5000), row(200, "out", 4300, fee=-500)]
    assert balance_flags(rows) == set()


def _rina_rows():
    p = next(p for p in demo_profiles() if p.borrower_id == "rina")
    txs = to_transactions(p, plan_weeks(p, date(2026, 6, 15), 4, 11), 11)
    return statement_rows(txs, 11)


def test_synthetic_statement_is_clean():
    assert balance_flags([asdict(r) for r in _rina_rows()]) == set()


def test_synthetic_balance_break_is_flagged():
    rows = _rina_rows()
    rows[5] = replace(rows[5], balance_paisa=rows[5].balance_paisa + 1000)
    assert balance_flags([asdict(r) for r in rows]) == {5}


FIXTURES = Path(__file__).parent / "fixtures"
RINA = ("synthetic_statement_rina_4w", "01000000001")
MORIOM = ("synthetic_statement_moriom_16w", "01000000002")
BREAK = ("synthetic_statement_balance_break", None)


def parsed(fixture):
    name, password = fixture
    return parse_pdf((FIXTURES / f"{name}.pdf").read_bytes(), password)


def truth(fixture):
    with open(FIXTURES / f"{fixture[0]}.csv", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def money(paisa):
    return f"{paisa // 100}.{paisa % 100:02d}"


@pytest.mark.parametrize("fixture", [RINA, MORIOM])
def test_rows_match_ground_truth(fixture):
    rows, expected = parsed(fixture)["rows"], truth(fixture)
    assert len(rows) == len(expected)
    for got, want in zip(rows, expected):
        assert (got["page"], got["row_index"]) == (int(want["page"]), int(want["row"]))
        assert got["date"].isoformat() == want["date"]
        assert got["description"] == want["description"]
        assert money(got["amount_paisa"]) == want["amount"]
        assert got["direction"] == want["direction"]


@pytest.mark.parametrize("fixture", [RINA, MORIOM])
def test_clean_statement_has_no_flags_or_warnings(fixture):
    result = parsed(fixture)
    assert all(r["flags"] == [] for r in result["rows"])
    assert result["warnings"] == []


def test_page_count_and_size():
    assert [p["page"] for p in parsed(MORIOM)["pages"]] == [1, 2, 3, 4, 5]
    page = parsed(RINA)["pages"][0]
    assert (round(page["width_pt"]), round(page["height_pt"])) == (595, 842)


def test_balance_break_flags_only_row_5():
    rows = parsed(BREAK)["rows"]
    assert [i for i, r in enumerate(rows) if r["flags"]] == [5]
    assert rows[5]["flags"] == ["balance_inconsistency"]


def test_send_money_carries_the_fee():
    for r in parsed(RINA)["rows"] + parsed(MORIOM)["rows"]:
        sent = r["description"].startswith("Send Money") and r["direction"] == "out"
        assert r["fee_paisa"] == (-500 if sent else 0)


def test_row_boxes_are_inside_the_page_and_ordered():
    result = parsed(MORIOM)
    for page in result["pages"]:
        rows = [r for r in result["rows"] if r["page"] == page["page"]]
        for r in rows:
            assert abs(r["bbox_x0"] - 30) <= 1
            assert r["bbox_x0"] < r["bbox_x1"] <= page["width_pt"]
            assert 0 <= r["bbox_top"] < r["bbox_bottom"] <= page["height_pt"]
        for above, below in pairwise(rows):
            assert above["bbox_bottom"] <= below["bbox_top"]


def test_period_and_totals_match_the_rows():
    result = parsed(RINA)
    rows = result["rows"]
    assert result["period"] == (rows[0]["date"], rows[-1]["date"])
    assert result["totals"] == {
        "in_paisa": sum(r["amount_paisa"] for r in rows if r["direction"] == "in"),
        "out_paisa": sum(r["amount_paisa"] - r["fee_paisa"] for r in rows if r["direction"] == "out"),
    }


def test_encrypted_pdf_without_password_asks_for_one():
    with pytest.raises(ParseError) as e:
        parse_pdf((FIXTURES / f"{RINA[0]}.pdf").read_bytes())
    assert e.value.code == "password_required"


def test_wrong_password_is_rejected_and_never_echoed():
    wrong = "99887766554"
    with pytest.raises(ParseError) as e:
        parse_pdf((FIXTURES / f"{RINA[0]}.pdf").read_bytes(), wrong)
    err = e.value
    assert err.code == "wrong_password"
    assert wrong not in str(err) + err.message + repr(err.details)


def test_non_pdf_is_unreadable():
    with pytest.raises(ParseError) as e:
        parse_pdf(b"not a pdf")
    assert e.value.code == "unreadable_pdf"


@pytest.mark.skipif(
    not (os.environ.get("CREDITLENS_REAL_STATEMENT") and os.environ.get("CREDITLENS_REAL_STATEMENT_PASSWORD")),
    reason="real statement env vars not set",
)
def test_real_statement_smoke():
    data = Path(os.environ["CREDITLENS_REAL_STATEMENT"]).read_bytes()
    result = parse_pdf(data, os.environ["CREDITLENS_REAL_STATEMENT_PASSWORD"])
    assert result["rows"]
    assert all(r["flags"] == [] for r in result["rows"])
    assert result["warnings"] == []


def test_line_top_uses_highest_word_in_footer_line():
    words = [{"text": t, "top": 815.0} for t in ("bKash", "Statement", "-", "NAME")]
    words += [{"text": t, "top": 814.4} for t in ("Page", "1", "of", "3")]
    assert _line_top(words, PAGE_RE) == 814.4


BOUNDS = [30, 88, 190, 335, 392, 449, 507, 565]


def test_column_index_is_clamped_with_one_point_tolerance():
    assert [_col(BOUNDS, x) for x in (29.98, 30.0, 570)] == [0, 0, 6]


def _w(text, top, x0):
    return {"text": text, "top": top, "x0": x0}


def test_words_within_one_point_share_a_row():
    words = [_w("Cash", 259.45, 100), _w("01-Jun-26", 259.5, 30), _w("10:00:00 AM", 259.5, 31)]
    groups = _group_rows(words, BOUNDS, 1)
    assert [[w["text"] for w in g] for g in groups] == [["01-Jun-26", "10:00:00 AM", "Cash"]]


def test_text_before_first_row_is_an_error():
    with pytest.raises(ParseError) as e:
        _group_rows([_w("stray", 100, 30), _w("01-Jun-26", 120, 30)], BOUNDS, 2)
    assert (e.value.code, e.value.details) == ("unreadable_row", {"page": 2, "row_index": 0})


def test_footer_is_the_bottom_most_page_line():
    words = [_w(t, 300, 30) for t in ("Page", "1", "of", "2")] + [_w(t, 814.4, 30) for t in ("Page", "1", "of", "2")]
    assert _line_top(words, PAGE_RE, last=True) == 814.4
    assert _line_top(words, PAGE_RE) == 300


def _pdf(pages, draw=None):
    buf = io.BytesIO()
    c = Canvas(buf)
    for _ in range(pages):
        if draw:
            c.drawString(50, 700, draw)
        c.showPage()
    c.save()
    return buf.getvalue()


def test_pdf_without_table_header_is_unrecognised():
    with pytest.raises(ParseError) as e:
        parse_pdf(_pdf(1, "hello"))
    assert e.value.code == "unrecognised_layout"


def test_unexpected_row_error_is_unrecognised_layout(monkeypatch):
    def boom(page):
        raise IndexError("secret statement text")

    monkeypatch.setattr(parser, "_page_rows", boom)
    with pytest.raises(ParseError) as e:
        parse_pdf((FIXTURES / f"{RINA[0]}.pdf").read_bytes(), RINA[1])
    assert e.value.code == "unrecognised_layout"
    assert e.value.details == {"page": 1}
    assert "secret" not in str(e.value)


def test_totals_mismatch_warning(monkeypatch):
    period, totals = parser._overview(_text_of(RINA))
    off = {"in_paisa": totals["in_paisa"] + 100, "out_paisa": totals["out_paisa"]}
    monkeypatch.setattr(parser, "_overview", lambda text: (period, off))
    assert "totals_mismatch" in parsed(RINA)["warnings"]


def _text_of(fixture):
    import pdfplumber

    with pdfplumber.open(FIXTURES / f"{fixture[0]}.pdf", password=fixture[1]) as pdf:
        return pdf.pages[0].extract_text()


def test_too_many_pages():
    with pytest.raises(ParseError) as e:
        parse_pdf(_pdf(51))
    assert (e.value.code, e.value.details) == ("too_many_pages", {"pages": 51})


def test_pdf_is_closed_when_page_limit_rejects_it(monkeypatch):
    real_open, closed = parser.pdfplumber.open, []

    def spy(*a, **kw):
        pdf = real_open(*a, **kw)
        real_close = pdf.close
        pdf.close = lambda: (closed.append(True), real_close())[1]
        return pdf

    monkeypatch.setattr(parser.pdfplumber, "open", spy)
    with pytest.raises(ParseError) as e:
        parse_pdf(_pdf(51))
    assert e.value.code == "too_many_pages"
    assert closed


def test_page_marker_inside_a_row_does_not_cut_the_page():
    rows = _rina_rows()
    i = next(i for i, r in enumerate(rows[:6]) if r.type == "Send Money")
    rows[i] = replace(rows[i], details=f"{rows[i].details} / Page 1 of 2")
    pdf, _ = render_statement(
        rows, name="RINA SYNTHETIC", account="01000000001", period=(date(2026, 6, 15), date(2026, 7, 12)),
        issued=datetime(2026, 7, 13, 9, 0),
    )  # fmt: skip
    got = parse_pdf(pdf)["rows"]
    assert len(got) == len(rows)
    assert got[i]["description"].endswith("Page 1 of 2")
