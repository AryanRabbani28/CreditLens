from datetime import date, timedelta

import pytest

from app.engine import synth
from app.engine.calendar import monday
from app.engine.forecast import (
    MIN_HISTORY_WEEKS,
    baseline,
    forecast,
    recent_median,
    seasonal_naive,
)


def weekly(start: date, values: list[int]) -> list[tuple[date, int]]:
    return [(start + timedelta(weeks=i), v) for i, v in enumerate(values)]


def cast_sales(member: synth.SimProfile) -> list[tuple[date, int]]:
    weeks = synth.weekly_truth(member, synth.CAST_END, synth.CAST_SEEDS[member.borrower_id])
    return [(w.week_start, w.sales_paisa) for w in weeks]


def test_recent_median_uses_only_the_last_eight_values():
    assert recent_median([900, 1, 2, 3, 4, 6, 7, 8, 9]) == 5
    assert recent_median([3, 1, 2]) == 2


def test_recent_median_rounds_to_int():
    assert recent_median([1, 2]) == 2
    assert isinstance(recent_median([1, 2]), int)


def test_seasonal_naive_aligns_on_the_previous_ramadan_not_the_52_week_lag():
    series = weekly(date(2025, 12, 1), list(range(62)))  # last week starts 2027-02-01
    target = monday(date(2027, 2, 8)) + timedelta(weeks=1)  # second week of Ramadan 2027
    source = monday(date(2026, 2, 19)) + timedelta(weeks=1)  # second week of Ramadan 2026
    expected = dict(series)[source]
    assert seasonal_naive(series, target) == expected
    assert expected != dict(series)[target - timedelta(weeks=52)]


def test_seasonal_naive_uses_the_value_52_weeks_earlier_for_a_non_event_week():
    series = weekly(date(2025, 7, 7), list(range(56)))
    target = date(2026, 8, 3)
    assert seasonal_naive(series, target) == dict(series)[date(2025, 8, 4)]


def test_seasonal_naive_is_none_when_the_lag_week_is_not_in_history():
    series = weekly(date(2026, 5, 4), list(range(12)))
    assert seasonal_naive(series, date(2026, 8, 3)) is None


def test_seasonal_naive_for_an_event_week_with_no_aligned_source_is_none_not_the_lag():
    series = weekly(date(2025, 12, 1), list(range(12)))  # ends 2026-02-16, which is the 52-week lag week
    target = date(2027, 2, 15)  # Ramadan 2027 week 2; aligned source 2026-02-23 is missing
    assert dict(series)[target - timedelta(weeks=52)] is not None
    assert seasonal_naive(series, target) is None


def test_seasonal_naive_for_the_first_event_has_no_previous_anchor_to_align_on():
    series = weekly(date(2024, 1, 1), list(range(80)))
    assert seasonal_naive(series, date(2025, 3, 3)) is None  # Ramadan 2025 has no earlier anchor


def test_baseline_falls_back_to_the_recent_median_and_says_so():
    series = weekly(date(2026, 5, 4), [500, 600, 700])
    assert baseline(series, date(2026, 8, 3)) == (600, "recent_median")


def test_baseline_reports_seasonal_naive_when_it_has_a_value():
    series = weekly(date(2025, 7, 7), list(range(56)))
    assert baseline(series, date(2026, 8, 3)) == (4, "seasonal_naive_event")


@pytest.mark.parametrize(
    "series",
    [
        [],
        weekly(date(2026, 6, 1), [500] * (MIN_HISTORY_WEEKS - 1)),
        weekly(date(2026, 6, 2), [500] * 12),  # Tuesday
        weekly(date(2026, 6, 1), [500] * 6) + weekly(date(2026, 7, 20), [500] * 6),  # gap
    ],
    ids=["empty", "too-short", "not-monday", "gap"],
)
def test_forecast_rejects_bad_input(series):
    with pytest.raises(ValueError):
        forecast(series)


def test_forecast_rejects_zero_horizons():
    with pytest.raises(ValueError):
        forecast(weekly(date(2026, 6, 1), [500] * 12), horizons=0)


def test_constant_series_forecasts_the_constant_with_a_collapsed_band():
    series = weekly(date(2026, 6, 1), [500_000] * 20)
    out = forecast(series, horizons=14)
    assert [p["horizon"] for p in out] == list(range(1, 15))
    for p in out:
        assert p["p25"] == p["p50"] == p["p75"] == 500_000
        assert p["week_start"] == series[-1][0] + timedelta(weeks=p["horizon"])
        assert p["provenance"] == "forecast"
    assert [p["zone"] for p in out] == (
        ["actionable"] * 4 + ["higher_uncertainty"] * 8 + ["illustrative"] * 2
    )


def test_band_is_empirical_with_enough_history_and_insufficient_with_the_minimum():
    long = forecast(weekly(date(2026, 6, 1), [500_000] * 20), horizons=3)
    short = forecast(weekly(date(2026, 6, 1), [500_000] * MIN_HISTORY_WEEKS), horizons=3)
    assert {p["band"] for p in long} == {"empirical"}
    assert {p["band"] for p in short} == {"insufficient_residuals"}


def test_far_horizons_reuse_the_residuals_of_a_nearer_horizon():
    out = forecast(weekly(date(2026, 6, 1), [500_000] * 20), horizons=12)
    assert out[-1]["band"] == "empirical"  # h=12 has 1 residual of its own


def test_point_source_and_both_baselines_are_reported():
    series = weekly(date(2025, 7, 7), [(i % 5 + 5) * 100_000 for i in range(56)])
    first = forecast(series, horizons=1)[0]
    assert first["point_source"] == "seasonal_naive_event"
    assert first["baseline_seasonal"] == dict(series)[date(2025, 8, 4)]
    assert first["baseline_median"] == recent_median([v for _, v in series])


def test_p25_p50_p75_are_ordered_and_non_negative_on_noisy_cast_sales():
    for member in synth.cast():
        for p in forecast(cast_sales(member)):
            assert 0 <= p["p25"] <= p["p50"] <= p["p75"], (member.borrower_id, p["horizon"])


def test_output_is_always_labelled_forecast_never_observed():
    for p in forecast(cast_sales(synth.cast()[0])):
        assert p["provenance"] == "forecast"
        assert "observed" not in p
