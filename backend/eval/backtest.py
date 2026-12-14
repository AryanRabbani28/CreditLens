"""Rolling-origin backtest of the weekly forecast on one series."""

from statistics import mean

from app.engine.forecast import MIN_HISTORY_WEEKS, baseline, forecast


def _bucket(h: int) -> str | None:
    return "1-4" if h <= 4 else "5-12" if h <= 12 else None


def backtest(series: list[tuple], horizons: int = 12) -> dict:
    # rows: (h, actual, p25, p50, p75, baseline_median, baseline_point), all paisa
    rows = []
    for origin in range(MIN_HISTORY_WEEKS, len(series)):
        history = series[:origin]
        for p in forecast(history, horizons):
            index = origin + p["horizon"] - 1
            if index < len(series):
                rows.append((
                    p["horizon"], series[index][1], p["p25"], p["p50"], p["p75"],
                    p["baseline_median"], baseline(history, p["week_start"])[0],
                ))  # fmt: skip
    models = {"recent_median": 5, "seasonal_naive_event": 6, "residual_quantile_p50": 3}  # row column of each prediction
    mae = {}
    for name, col in models.items():
        errors = {}
        for r in rows:
            if b := _bucket(r[0]):
                errors.setdefault(b, []).append(abs(r[1] - r[col]))
        mae[name] = {b: round(mean(e) / 100, 2) for b, e in sorted(errors.items())}
    cols = {"p25": 2, "p50": 3, "p75": 4}
    coverage = {q: round(sum(r[1] <= r[c] for r in rows) / len(rows), 3) for q, c in cols.items()} if rows else {}
    return {"n": len(rows), "mae": mae, "coverage": coverage}
