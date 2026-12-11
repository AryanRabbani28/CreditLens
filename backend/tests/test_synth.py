from datetime import date, timedelta
from statistics import median

import pytest

from app.engine.categories import CATEGORIES
from app.engine.synth import demo_profiles, plan_weeks, to_transactions

START = date(2026, 1, 5)  # a Monday
WEEKS = 16


def _rows(profile, seed=0):
    return to_transactions(profile, plan_weeks(profile, START, WEEKS, seed), seed)


def _sum(rows, category, week_start):
    end = week_start + timedelta(days=7)
    return sum(
        r["amount_paisa"]
        for r in rows
        if r["category"] == category and week_start.isoformat() <= r["date"] < end.isoformat()
    )


def test_same_seed_is_identical():
    p = demo_profiles()[0]
    assert plan_weeks(p, START, WEEKS, 3) == plan_weeks(p, START, WEEKS, 3)
    assert _rows(p, 3) == _rows(p, 3)


def test_different_seed_changes_income():
    p = demo_profiles()[0]
    a = [w.income_paisa for w in plan_weeks(p, START, WEEKS, 1)]
    b = [w.income_paisa for w in plan_weeks(p, START, WEEKS, 2)]
    assert a != b


def test_lean_weeks_are_below_median_income():
    for p in demo_profiles():
        for seed in range(10):
            plan = plan_weeks(p, START, WEEKS, seed)
            med = median(w.income_paisa for w in plan)
            leans = [w for w in plan if w.lean]
            assert leans
            assert all(w.income_paisa < med for w in leans)


def test_weekly_rows_sum_to_plan():
    for p in demo_profiles():
        plan = plan_weeks(p, START, WEEKS, 0)
        rows = to_transactions(p, plan, 0)
        for w in plan:
            assert _sum(rows, "business_income", w.week_start) == w.income_paisa
            assert _sum(rows, "business_expense", w.week_start) == w.business_expense_paisa
            assert _sum(rows, "household_expense", w.week_start) == w.household_paisa


def test_instalment_row_once_per_week_or_never():
    for p in demo_profiles():
        rows = _rows(p)
        repayments = [r for r in rows if r["category"] == "loan_repayment"]
        assert len(repayments) == (WEEKS if p.instalment_taka > 0 else 0)


def test_disbursement_on_first_day():
    for p in demo_profiles():
        rows = [r for r in _rows(p) if r["category"] == "loan_disbursement"]
        if p.instalment_taka > 0:
            assert [(r["date"], r["amount_paisa"], r["direction"]) for r in rows] == [
                (START.isoformat(), p.instalment_taka * 46 * 100, "in")
            ]
        else:
            assert rows == []


def test_disbursement_is_first_row():
    for p in demo_profiles():
        if p.instalment_taka > 0:
            assert _rows(p)[0]["category"] == "loan_disbursement"


def test_row_shape_and_values():
    rows = [r for p in demo_profiles() for r in _rows(p)]
    for r in rows:
        assert set(r) == {
            "id", "date", "description", "amount_paisa", "direction",
            "category", "provenance", "synthetic",
        }  # fmt: skip
        assert type(r["amount_paisa"]) is int and r["amount_paisa"] > 0
        assert r["direction"] in {"in", "out"}
        assert r["category"] in CATEGORIES
        assert r["synthetic"] is True
        assert r["provenance"] == "observed"


def test_ids_unique_dates_sorted_and_in_range():
    for p in demo_profiles():
        rows = _rows(p)
        ids = [r["id"] for r in rows]
        assert len(set(ids)) == len(ids)
        assert ids == [f"{p.borrower_id}-{n:04d}" for n in range(len(rows))]
        dates = [r["date"] for r in rows]
        assert dates == sorted(dates)
        assert dates[0] >= START.isoformat()
        assert dates[-1] < (START + timedelta(weeks=WEEKS)).isoformat()


def test_phone_numbers_use_unallocated_prefix():
    import re

    for p in demo_profiles():
        for r in _rows(p):
            for number in re.findall(r"\d{11}", r["description"]):
                assert number.startswith("010")


def test_demo_profiles_cover_eight_borrowers():
    profiles = demo_profiles()
    assert len(profiles) == 8
    assert len({p.borrower_id for p in profiles}) == 8
    assert all(len(_rows(p)) > 0 for p in profiles)


def test_non_monday_start_raises():
    with pytest.raises(ValueError):
        plan_weeks(demo_profiles()[0], date(2026, 1, 6), 4, 0)
