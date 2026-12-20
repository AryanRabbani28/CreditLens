from datetime import date

import pytest

from app.engine.portfolio import lean_weeks_next4, next_instalment, portfolio_status

TODAY = date(2026, 12, 21)  # a Monday
STALE = {"type": "stale_records"}
PRESSURE = {"type": "pressure_week"}


def status(alerts=(), has_records=True, ok=True, lean=0, zero=False):
    return portfolio_status(has_records, ok, list(alerts), lean, zero)


def test_status_rules_in_order():
    assert status([STALE, PRESSURE], has_records=False, ok=False, lean=3) == "stale"  # stale beats alert
    assert status([PRESSURE, STALE]) == "stale"
    assert status([PRESSURE], has_records=False, ok=False, lean=3) == "alert"  # alert beats new
    assert status(has_records=False, ok=False, lean=3) == "new"  # new beats insufficient
    assert status(ok=False, lean=3) == "insufficient_evidence"  # insufficient beats watch
    assert status(lean=1) == "watch"
    assert status(zero=True) == "watch"  # zero capacity is never healthy
    assert status(ok=False, zero=True) == "insufficient_evidence"
    assert status() == "healthy"


def points(*p25):
    return [{"horizon": i + 1, "p25": v} for i, v in enumerate(p25)]


def test_lean_weeks_next4():
    assert lean_weeks_next4(points(100, 99, 50, 200), 100) == 2  # strictly below the threshold
    assert lean_weeks_next4(points(100, 100, 100, 100, 1, 1), 100) == 0  # only the first 4 points count
    assert lean_weeks_next4(points(1, 1, 1, 1, 1), 100) == 4
    assert lean_weeks_next4(points(1, 1), None) == 0
    assert lean_weeks_next4([], 100) == 0


def loan_row(day, amount=150_000):
    return {"date": day, "amount_paisa": amount}


def planned(*weeks):
    return [{"week_start": w, "instalment": v} for w, v in weeks]


def test_next_instalment_planned_wins_and_skips_past_weeks():
    plan = planned((date(2026, 12, 14), 111), (date(2026, 12, 28), 222), (date(2027, 1, 4), 333))
    rows = [loan_row(date(2026, 12, 20), 999)]
    assert next_instalment(plan, rows, TODAY) == {"date": date(2026, 12, 28), "amount_paisa": 222}
    # a week starting today still counts
    assert next_instalment(planned((TODAY, 5)), [], TODAY) == {"date": TODAY, "amount_paisa": 5}
    # the earliest week is chosen whatever the order
    assert next_instalment(planned((date(2027, 1, 4), 3), (date(2026, 12, 28), 2)), [], TODAY)["amount_paisa"] == 2


@pytest.mark.parametrize("last, expected", [
    (date(2026, 12, 7), date(2026, 12, 21)),  # lands exactly on today
    (date(2026, 12, 8), date(2026, 12, 22)),
    (date(2026, 12, 20), date(2026, 12, 27)),  # last payment yesterday: next one a week later
    (date(2026, 12, 21), date(2026, 12, 28)),  # paid today: k >= 1, so not today again
    (date(2026, 11, 1), date(2026, 12, 27)),  # a long gap still projects forward by whole weeks
])
def test_next_instalment_projects_the_newest_observed_payment(last, expected):
    rows = [loan_row(date(2026, 10, 1), 1), loan_row(last, 150_000), loan_row(date(2026, 9, 1), 2)]
    assert next_instalment([], rows, TODAY) == {"date": expected, "amount_paisa": 150_000}


def test_next_instalment_falls_back_when_the_plan_is_over():
    stale_plan = planned((date(2026, 12, 14), 111))
    assert next_instalment(stale_plan, [loan_row(date(2026, 12, 7))], TODAY)["amount_paisa"] == 150_000
    assert next_instalment(stale_plan, [], TODAY) is None
    assert next_instalment([], [], TODAY) is None
