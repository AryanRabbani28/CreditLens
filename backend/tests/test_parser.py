from dataclasses import asdict, replace
from datetime import date

from app.engine.parser import balance_flags
from app.engine.statement_pdf import statement_rows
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
