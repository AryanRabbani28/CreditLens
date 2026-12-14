import math
import re
import time
from collections import Counter
from datetime import date, timedelta
from itertools import pairwise
from pathlib import Path
from statistics import correlation, mean, median, quantiles

import pytest

from app.engine.categories import CATEGORIES
from app.engine.synth import (
    ARCHETYPES,
    CALENDAR_END,
    CAST_END,
    CAST_SEEDS,
    DEV_SEEDS,
    EVAL_SEEDS,
    ORIGIN,
    SimProfile,
    cast,
    demo_profiles,
    household_season,
    plan_weeks,
    principal_for_instalment,
    sales_season,
    sample_profiles,
    to_transactions,
    total_repayment_ratio,
    weekly_truth,
)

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


# --- S4: weekly truth, calendar and cast ---


def _sim(archetype="vegetable", **kw):
    base = {
        "borrower_id": "t", "archetype": archetype, "base_weekly_sales_taka": 10_000, "cost_ratio": 0.5,
        "household_weekly_taka": 4_000, "other_income_weekly_taka": 1_000, "instalment_taka": 1_000,
        "school_children": False,
    }  # fmt: skip
    return SimProfile(**{**base, **kw})


def _monday(d):
    return d - timedelta(days=d.weekday())


def _in_ramadan_2026(ws):
    start, end = date(2026, 2, 19), date(2026, 3, 20)
    return sum(start <= ws + timedelta(i) <= end for i in range(7)) >= 4


def test_weekly_truth_is_deterministic_per_seed():
    p = _sim()
    assert weekly_truth(p, CAST_END, 5) == weekly_truth(p, CAST_END, 5)
    assert weekly_truth(p, CAST_END, 5) != weekly_truth(p, CAST_END, 6)


def test_weekly_truth_prefix_is_stable():
    p = _sim(school_children=True)
    short = weekly_truth(p, date(2026, 6, 1), 7)
    assert short == weekly_truth(p, CAST_END, 7)[: len(short)]


def test_weekly_truth_weeks_are_consecutive_mondays_within_end():
    weeks = weekly_truth(_sim(), CAST_END, 0)
    assert weeks[0].week_start == ORIGIN
    assert all(b.week_start - a.week_start == timedelta(days=7) for a, b in pairwise(weeks))
    assert weeks[-1].week_start + timedelta(days=7) <= CAST_END
    assert weeks[-1].week_start + timedelta(days=14) > CAST_END


def test_weekly_truth_rejects_bad_ranges_and_archetypes():
    with pytest.raises(ValueError):
        weekly_truth(_sim(), CALENDAR_END + timedelta(days=1), 0)
    with pytest.raises(ValueError):
        weekly_truth(_sim(), ORIGIN + timedelta(days=7), 0)
    with pytest.raises(ValueError):
        weekly_truth(_sim("ice_cream"), CAST_END, 0)


def test_calendar_multipliers():
    assert sales_season("tea_stall", date(2026, 3, 2)) == 0.5  # mid-Ramadan, not winter
    assert sales_season("tea_stall", _monday(date(2026, 3, 21))) == 0.5  # Eid overrides Ramadan
    assert sales_season("tailor", date(2026, 2, 23)) == 2.0  # 3 weeks before Eid al-Fitr
    assert household_season(_monday(date(2026, 3, 21))) == 1.8
    assert household_season(date(2026, 4, 27)) == 1.0
    assert sales_season("grocery", date(2026, 4, 27)) == 1.0


def test_tea_stall_ramadan_weeks_are_below_median():
    for seed in range(20):
        weeks = weekly_truth(_sim("tea_stall"), CAST_END, seed)
        med = median(w.sales_paisa for w in weeks)
        ramadan = [w for w in weeks if _in_ramadan_2026(w.week_start)]
        assert ramadan and all(w.sales_paisa < med for w in ramadan)


def test_household_spending_peaks_in_eid_week():
    eid = _monday(date(2026, 3, 21))
    for seed in range(20):
        weeks = weekly_truth(_sim(), CAST_END, seed)
        med = median(w.household_paisa for w in weeks)
        assert next(w for w in weeks if w.week_start == eid).household_paisa >= 1.4 * med


def _noise(w, p):
    return w.sales_paisa / 100 / (p.base_weekly_sales_taka * w.season * w.shock)


def test_sales_noise_is_autocorrelated_around_one():
    p = _sim("vegetable")
    runs = [[_noise(w, p) for w in weekly_truth(p, CAST_END, s)] for s in range(200)]
    lag1 = mean(correlation([math.log(x) for x in r[:-1]], [math.log(x) for x in r[1:]]) for r in runs)
    assert 0.3 <= lag1 <= 0.7
    assert abs(mean(x for r in runs for x in r) - 1.0) < 0.03


def test_repayment_ratio_and_principal():
    assert total_repayment_ratio() == pytest.approx(1.1122, abs=1e-4)
    assert abs(principal_for_instalment(1500_00) * total_repayment_ratio() - 46 * 1500_00) < 100


BANDS = {  # (low, high) P25 of the last 12 weekly surpluses, taka
    "shahana": (1500, math.inf), "kulsum": (1500, math.inf),
    "rina": (300, 1500), "jahanara": (300, 1500),
    "moriom": (-math.inf, 300),
    "ayesha": (0.01, math.inf), "nasima": (0.01, math.inf), "rokeya": (0.01, math.inf),  # only "not broke"
}  # fmt: skip


@pytest.mark.parametrize("member", cast(), ids=lambda m: m.borrower_id)
def test_cast_member_sits_in_its_surplus_band(member):
    last12 = weekly_truth(member, CAST_END, CAST_SEEDS[member.borrower_id])[-12:]
    p25 = quantiles([w.surplus_paisa for w in last12], n=4)[0] / 100
    low, high = BANDS[member.borrower_id]
    assert low <= p25 < high


def test_cast_matches_demo_profiles_and_constraints():
    demo = {p.borrower_id: p for p in demo_profiles()}
    assert [m.borrower_id for m in cast()] == list(demo)
    for m in cast():
        assert m.instalment_taka == demo[m.borrower_id].instalment_taka
        assert m.archetype in ARCHETYPES
        assert 4000 <= m.household_weekly_taka <= 6500
        assert 0 <= m.other_income_weekly_taka <= 6000
        assert 0 <= CAST_SEEDS[m.borrower_id] <= 199
        grocery = m.archetype == "grocery"
        assert (0.80 <= m.cost_ratio <= 0.88) if grocery else (0.30 <= m.cost_ratio <= 0.65)
        assert (21_000 <= m.base_weekly_sales_taka <= 42_000) or not grocery


def test_surplus_is_sales_minus_costs_plus_other_income_minus_spending():
    for w in weekly_truth(_sim(), CAST_END, 0):
        assert w.surplus_paisa == (
            w.sales_paisa - w.business_cost_paisa + w.other_income_paisa
            - w.household_paisa - w.instalment_paisa
        )  # fmt: skip


# --- S5: population sampler and seed ranges ---

WEIGHTS = {
    "grocery": 0.20, "tea_stall": 0.15, "tailor": 0.15, "vegetable": 0.10,
    "fish": 0.10, "poultry": 0.10, "parlour": 0.10, "handicraft": 0.10,
}  # fmt: skip


def test_sample_profiles_is_deterministic_per_seed():
    assert sample_profiles(50, 3) == sample_profiles(50, 3)
    assert sample_profiles(50, 3) != sample_profiles(50, 4)


def test_sample_profiles_and_weekly_truth_are_fast():
    start = time.process_time()
    for p in sample_profiles(200, 0):
        weekly_truth(p, CAST_END, 0)
    assert time.process_time() - start < 5


def test_sample_profiles_archetype_shares_match_weights():
    profiles = sample_profiles(2000, 1)
    counts = Counter(p.archetype for p in profiles)
    assert set(counts) == set(WEIGHTS)
    for name, weight in WEIGHTS.items():
        assert abs(counts[name] / len(profiles) - weight) <= 0.05


def test_sample_profiles_parameters_stay_within_bounds():
    defaults = {m.archetype: m for m in cast()}
    profiles = sample_profiles(500, 2)
    assert len({p.borrower_id for p in profiles}) == len(profiles)
    for p in profiles:
        d = defaults[p.archetype]
        for field in ("base_weekly_sales_taka", "household_weekly_taka", "other_income_weekly_taka"):
            assert 0.7 * getattr(d, field) - 50 <= getattr(p, field) <= 1.3 * getattr(d, field) + 50
        assert p.cost_ratio <= 0.95
        assert p.instalment_taka == 0 or 1000 <= p.instalment_taka <= 2000


def test_dev_and_eval_seed_ranges_are_disjoint():
    assert not set(DEV_SEEDS) & set(EVAL_SEEDS)
    assert set(CAST_SEEDS.values()) <= set(DEV_SEEDS)


def test_eval_seeds_stay_unused_in_tests():
    for path in Path(__file__).parent.rglob("*.py"):
        assert not re.search(r"\b10[01]\d\d\b", path.read_text(encoding="utf-8")), path
