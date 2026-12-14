from datetime import date

from app.engine.calendar import ANCHORS, RAMADAN, in_ramadan, monday


def test_anchors_are_sorted_dates():
    for kind, dates in ANCHORS.items():
        assert list(dates) == sorted(dates), kind
        assert all(isinstance(d, date) for d in dates), kind


def test_ramadan_anchors_are_the_ramadan_start_dates():
    assert ANCHORS["ramadan"] == tuple(start for start, _ in RAMADAN)


def test_in_ramadan_needs_four_days_inside_and_eid_overrides():
    assert in_ramadan(monday(date(2026, 3, 2)))
    assert not in_ramadan(monday(date(2026, 3, 21)))  # Eid al-Fitr week
    assert not in_ramadan(monday(date(2026, 8, 3)))
