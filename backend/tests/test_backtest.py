from datetime import date, timedelta

from app.engine import synth
from eval.backtest import backtest


def test_rolling_origin_mae_and_coverage_by_hand():
    taka = [500, 520, 480, 500, 510, 490, 500, 500, 600, 300]
    series = [(date(2026, 7, 6) + timedelta(weeks=i), v * 100) for i, v in enumerate(taka)]
    result = backtest(series, horizons=1)
    # origin 8 predicts 500 for actual 600 (miss 100); origin 9 predicts 500 for actual 300 (miss 200)
    assert result["n"] == 2
    assert result["mae"]["recent_median"] == {"1-4": 150.0}
    assert result["mae"]["seasonal_naive_event"] == {"1-4": 150.0}  # no year of history: falls back to the median
    assert result["mae"]["residual_quantile_p50"] == {"1-4": 150.0}  # no residuals yet: band collapses to the point
    assert result["coverage"] == {"p25": 0.5, "p50": 0.5, "p75": 0.5}


def test_far_horizon_bucket_is_missing_when_no_points_reach_it():
    series = [(date(2026, 7, 6) + timedelta(weeks=i), 500_000) for i in range(14)]
    result = backtest(series, horizons=12)
    assert set(result["mae"]["recent_median"]) == {"1-4", "5-12"}
    short = backtest(series[:9], horizons=12)
    assert set(short["mae"]["recent_median"]) == {"1-4"}


def test_pooled_cast_coverage_is_plausible_on_dev_data():
    scored = {"p25": 0.0, "p50": 0.0, "p75": 0.0}
    total = 0
    for member in synth.cast():
        weeks = synth.weekly_truth(member, synth.CAST_END, synth.CAST_SEEDS[member.borrower_id])
        result = backtest([(w.week_start, w.sales_paisa) for w in weeks])
        total += result["n"]
        for q in scored:
            scored[q] += result["coverage"][q] * result["n"]
    coverage = {q: s / total for q, s in scored.items()}
    assert 0.10 <= coverage["p25"] <= 0.40, coverage
    assert 0.60 <= coverage["p75"] <= 0.90, coverage
