"""Bangladesh festival and season calendar shared by the synthetic generator and the forecaster."""

from datetime import date, timedelta

# Festival dates. 2025 dates are from memory (verify). 2027 Ramadan and Eid al-Fitr are astronomical forecasts.
FITR = (date(2025, 3, 31), date(2026, 3, 21), date(2027, 3, 10))
ADHA = (date(2025, 6, 7), date(2026, 5, 27))
PUJA = (date(2025, 10, 2), date(2026, 10, 20))
RAMADAN = (
    (date(2025, 3, 2), date(2025, 3, 30)),
    (date(2026, 2, 19), date(2026, 3, 20)),
    (date(2027, 2, 8), date(2027, 3, 9)),
)
WINTER, JANUARY, MONSOON, FLOOD = (12, 1, 2), (1,), (6, 7, 8, 9), (7, 8)

ANCHORS = {  # moving (lunar / lunisolar) events; a 52-week lag misaligns these, so the seasonal baseline aligns on them
    "ramadan": tuple(start for start, _ in RAMADAN),
    "eid_al_adha": ADHA,
    "puja": PUJA,
}


def monday(d: date) -> date:
    return d - timedelta(days=d.weekday())


def is_week_of(ws: date, dates) -> bool:
    return any(monday(d) == ws for d in dates)


def weeks_before(ws: date, dates, n: int) -> bool:
    """True if ws is one of the n weeks immediately before the week of any date."""
    return any(0 < (monday(d) - ws).days // 7 <= n for d in dates)


def in_months(ws: date, months) -> bool:
    return sum((ws + timedelta(i)).month in months for i in range(7)) >= 4


def in_ramadan(ws: date) -> bool:
    inside = any(sum(a <= ws + timedelta(i) <= b for i in range(7)) >= 4 for a, b in RAMADAN)
    return inside and not is_week_of(ws, FITR)  # Eid overrides Ramadan
