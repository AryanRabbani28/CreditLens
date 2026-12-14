"""Weekly cash-flow forecast: baselines plus residual quantiles. Amounts are integer paisa.

A weekly series is list[(week_start Monday, paisa)], consecutive weeks, oldest first.
Every output point is a forecast, never an observed value.
"""

import itertools
import math
import statistics
from datetime import date, timedelta

from app.engine.calendar import ANCHORS, monday

MIN_HISTORY_WEEKS = 8
RECENT_WINDOW = 8
MODEL_ID, MODEL_VERSION = "residual_quantile", "0.1"

_MAX_RESIDUALS = 26  # most recent in-sample misses kept per horizon
_MIN_RESIDUALS = 6
_FLOOR = 100  # paisa; keeps the log ratio finite on zero weeks
_EVENT_WINDOW = range(-3, 6)  # weeks relative to an anchor that count as "near" it


def recent_median(values: list[int]) -> int:
    return round(statistics.median(values[-RECENT_WINDOW:]))


def seasonal_naive(series: list[tuple[date, int]], target: date) -> int | None:
    """Value from the same point of the previous event (or 52 weeks ago), or None when that week is not in history."""
    by_week = dict(series)
    nearest = None  # (|k|, k, kind, anchor); strict < keeps the earliest kind on ties
    for kind, anchors in ANCHORS.items():
        for a in anchors:
            k = (target - monday(a)).days // 7
            if k in _EVENT_WINDOW and (nearest is None or abs(k) < nearest[0]):
                nearest = (abs(k), k, kind, a)
    if nearest is None:
        return by_week.get(target - timedelta(weeks=52))
    _, k, kind, a = nearest
    earlier = [p for p in ANCHORS[kind] if p < a]
    # an event week never falls back to the 52-week lag: a lunar event drifts ~11 days a year
    return by_week.get(monday(max(earlier)) + timedelta(weeks=k)) if earlier else None


def baseline(series: list[tuple[date, int]], target: date) -> tuple[int, str]:
    value = seasonal_naive(series, target)
    if value is not None:
        return value, "seasonal_naive_event"
    return recent_median([v for _, v in series]), "recent_median"


def _validate(series: list[tuple[date, int]]) -> None:
    if not series:
        raise ValueError("series is empty")
    if any(d.weekday() != 0 for d, _ in series):
        raise ValueError("week starts must be Mondays")
    if any(b - a != timedelta(weeks=1) for (a, _), (b, _) in itertools.pairwise(series)):
        raise ValueError("weeks must be consecutive")


def _residuals(series: list[tuple[date, int]], h: int) -> list[float]:
    """Log misses of the baseline made h weeks ahead, on this borrower's own history."""
    out = []
    for t in range(max(MIN_HISTORY_WEEKS + h - 1, len(series) - _MAX_RESIDUALS), len(series)):
        b = baseline(series[: t - h + 1], series[t][0])[0]
        out.append(math.log(max(series[t][1], _FLOOR) / max(b, _FLOOR)))
    return out


def forecast(series: list[tuple[date, int]], horizons: int = 12) -> list[dict]:
    _validate(series)
    if len(series) < MIN_HISTORY_WEEKS:
        raise ValueError(f"need at least {MIN_HISTORY_WEEKS} weeks of history")
    if horizons < 1:
        raise ValueError("horizons must be >= 1")
    values = [v for _, v in series]
    out = []
    usable: list[float] = []  # residuals of the largest horizon so far that had enough of its own
    for h in range(1, horizons + 1):
        target = series[-1][0] + timedelta(weeks=h)
        point, point_source = baseline(series, target)
        residuals = _residuals(series, h)
        if len(residuals) >= _MIN_RESIDUALS:
            usable = residuals
        # ponytail: residual quantiles from the borrower's own past misses; ceiling: no regressors, bands don't
        # widen beyond what history shows; upgrade path: LightGBM quantile model if it beats this in the backtest.
        band = "empirical" if usable else "insufficient_residuals"
        use = usable or [0.0]
        q25, q50, q75 = (
            statistics.quantiles(use, n=4, method="inclusive") if len(use) > 1 else (use[0],) * 3
        )
        # P50 is the baseline itself; past misses (centred on their median) only set the band width
        p25, p50, p75 = (max(0, round(point * math.exp(q - q50))) for q in (q25, q50, q75))
        out.append(
            {
                "week_start": target,
                "horizon": h,
                "p25": p25,
                "p50": p50,
                "p75": p75,
                "baseline_median": recent_median(values),
                "baseline_seasonal": seasonal_naive(series, target),
                "point_source": point_source,
                "band": band,
                "zone": "actionable" if h <= 4 else "higher_uncertainty" if h <= 12 else "illustrative",
                "provenance": "forecast",
            }
        )
    return out
