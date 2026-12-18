from datetime import date, timedelta

from app.engine import synth
from app.engine.synth import WeekTruth
from eval.backtest import backtest, backtest_rows, merge, summary, tally
from eval.run import deductions, pressure_summary, score, score_borrower

START = date(2026, 1, 5)  # a Monday


def weeks(n, sales=500_000, cost=200_000, other=100_000, household=300_000, instalment=150_000):
    return [
        WeekTruth(START + timedelta(weeks=i), sales, cost, other, household, instalment, 1.0, 1.0)
        for i in range(n)
    ]


def test_merge_adds_nested_sums_and_keeps_one_sided_keys():
    a = {"n": 2, "err": {"m": {"1-4": [10, 2]}}}
    b = {"n": 3, "err": {"m": {"1-4": [5, 1], "5-12": [7, 1]}}}
    assert merge(a, b) == {"n": 5, "err": {"m": {"1-4": [15, 3], "5-12": [7, 1]}}}


def test_pooled_tallies_equal_one_tally_over_all_rows():
    population = synth.sample_profiles(2, 7)  # dev seed
    rows = [backtest_rows([(w.week_start, w.sales_paisa) for w in synth.weekly_truth(p, synth.CAST_END, 7)])
            for p in population]
    assert summary(merge(tally(rows[0]), tally(rows[1]))) == summary(tally(rows[0] + rows[1]))
    series = [(w.week_start, w.sales_paisa) for w in synth.weekly_truth(population[0], synth.CAST_END, 7)]
    assert summary(tally(rows[0])) == backtest(series)


def test_deductions_are_the_mean_of_the_weeks_before_the_origin():
    w = weeks(10)  # cost 200k + household 300k + instalment 150k - other 100k = 550k a week
    w[0] = WeekTruth(w[0].week_start, 0, 0, 0, 0, 0, 1.0, 1.0)  # 0
    w[7] = WeekTruth(w[7].week_start, 0, 200_000, 100_000, 380_000, 150_000, 1.0, 1.0)  # 630k
    w[8] = WeekTruth(w[8].week_start, 0, 999_999, 0, 999_999, 0, 1.0, 1.0)  # 1,999,998
    assert deductions(w, 8) == (0 + 6 * 550_000 + 630_000) / 8  # weeks 0-7; the origin week itself is unseen
    assert deductions(w, 9) == (6 * 550_000 + 630_000 + 1_999_998) / 8  # weeks 1-8: the 8-week window slides


def test_every_short_week_is_flagged_when_p25_cannot_cover_the_deductions():
    # surplus 500k - 200k + 100k - 300k - 150k = -50k every week; constant series, so P25 = 500k < 550k deductions
    acc = score_borrower(weeks(20))
    # rows: origins 8..19 reach min(12, 20 - origin) weeks ahead; 42 of them are 1-4 weeks ahead, 36 are 5-12
    assert acc["pressure"]["p25"] == {"1-4": [42, 0, 0, 0], "5-12": [36, 0, 0, 0]}  # [tp, fn, fp, tn]
    assert acc["forecast"]["n"] == 78


def test_no_week_is_flagged_when_every_week_has_a_surplus():
    acc = score_borrower(weeks(20, household=200_000))  # surplus +50k, P25 500k > 450k deductions
    assert acc["pressure"]["recent_median"] == {"1-4": [0, 0, 0, 42], "5-12": [0, 0, 0, 36]}


def test_pressure_summary_by_hand():
    out = pressure_summary({"p25": {"1-4": [3, 1, 2, 10]}})
    assert out == {"p25": {"1-4": {"recall": 0.75, "precision": 0.6, "pressureWeeks": 4, "flaggedWeeks": 5}}}
    empty = pressure_summary({"p25": {"1-4": [0, 0, 0, 10]}})["p25"]["1-4"]
    assert empty["recall"] is None and empty["precision"] is None  # nothing to measure, not a perfect score


def test_score_counts_add_up_on_a_dev_seed():
    acc = score(3, 4, synth.CAST_END)
    assert acc["borrowers"] == 4
    assert acc["weeks"] == 4 * len(synth.weekly_truth(synth.cast()[0], synth.CAST_END, 0))
    for rule in acc["pressure"].values():
        assert sum(sum(cell) for cell in rule.values()) == acc["forecast"]["n"]
