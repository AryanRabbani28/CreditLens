"""Rolling-origin backtest of the weekly forecast on one series, with sums that pool across many series."""

from app.engine.forecast import MIN_HISTORY_WEEKS, baseline, forecast

MODELS = {"recent_median": 5, "seasonal_naive_event": 6, "residual_quantile_p50": 3}  # row column of each prediction
QUANTILES = {"p25": 2, "p50": 3, "p75": 4}


def bucket(h: int) -> str | None:
    return "1-4" if h <= 4 else "5-12" if h <= 12 else None


def backtest_rows(series: list[tuple], horizons: int = 12) -> list[tuple]:
    """(h, actual, p25, p50, p75, baseline_median, baseline_point, origin), paisa. The forecast saw series[:origin]."""
    rows = []
    for origin in range(MIN_HISTORY_WEEKS, len(series)):
        history = series[:origin]
        for p in forecast(history, horizons):
            index = origin + p["horizon"] - 1
            if index < len(series):
                rows.append((
                    p["horizon"], series[index][1], p["p25"], p["p50"], p["p75"],
                    p["baseline_median"], baseline(history, p["week_start"])[0], origin,
                ))  # fmt: skip
    return rows


def tally(rows: list[tuple]) -> dict:
    """Sums and counts only, so tallies of many series merge into one pooled result."""
    acc = {"n": len(rows), "err": {m: {} for m in MODELS}, "below": dict.fromkeys(QUANTILES, 0)}
    for r in rows:
        for q, col in QUANTILES.items():
            acc["below"][q] += r[1] <= r[col]
        if b := bucket(r[0]):
            for m, col in MODELS.items():
                cell = acc["err"][m].setdefault(b, [0, 0])  # [sum of absolute errors, count]
                cell[0] += abs(r[1] - r[col])
                cell[1] += 1
    return acc


def merge(a, b):
    """Add two tallies of the same shape; a key on one side only is kept as it is."""
    if isinstance(a, dict):
        return {k: merge(a[k], b[k]) if k in a and k in b else a.get(k, b.get(k)) for k in a | b}
    if isinstance(a, list):
        return [x + y for x, y in zip(a, b, strict=True)]
    return a + b


def summary(acc: dict) -> dict:
    """MAE in taka per model and horizon bucket; coverage = share of points whose actual was at or below the quantile."""
    mae = {m: {b: round(s / n / 100, 2) for b, (s, n) in sorted(cells.items())} for m, cells in acc["err"].items()}
    coverage = {q: round(k / acc["n"], 3) for q, k in acc["below"].items()} if acc["n"] else {}
    return {"n": acc["n"], "mae": mae, "coverage": coverage}


def backtest(series: list[tuple], horizons: int = 12) -> dict:
    return summary(tally(backtest_rows(series, horizons)))
