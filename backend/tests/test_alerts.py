from datetime import date, timedelta

from app.engine.alerts import pressure_weeks, stale_records
from app.engine.evidence import statement_row_ref

TODAY = date(2026, 12, 17)


def tx(days_old, page=1, row_index=0):
    return {"date": TODAY - timedelta(days=days_old), "document_id": "doc-1", "page": page,
            "row_index": row_index, "bbox": (1.0, 2.0, 3.0, 4.0)}


def test_no_transactions():
    assert stale_records([], TODAY) is None


def test_exactly_max_age_is_not_stale():
    assert stale_records([tx(14)], TODAY) is None


def test_one_day_over_alerts():
    row = tx(15)
    alert = stale_records([tx(30), row], TODAY)
    assert alert == {
        "type": "stale_records", "triggered_at": "2026-12-17", "age_days": 15,
        "message": {"en": "Records last updated 15 days ago. Stale records cannot support a current health assessment.",
                    "bn": "রেকর্ড ১৫ দিন আগে শেষ হালনাগাদ হয়েছে। পুরোনো রেকর্ড দিয়ে বর্তমান অবস্থা যাচাই করা যায় না।"},
        "rule": {"en": "Newest statement row older than 14 days", "bn": "সবচেয়ে নতুন স্টেটমেন্ট সারি ১৪ দিনের বেশি পুরোনো"},
        "facts": [{"en": "Newest statement row: 2 Dec 2026", "bn": "সবচেয়ে নতুন স্টেটমেন্ট সারি: ২ ডিসেম্বর ২০২৬"}],
        "refs": [statement_row_ref(row)]}


def test_latest_row_wins_ties_by_page_then_row_index_in_any_order():
    rows = [tx(20, page=2, row_index=5), tx(20, page=3, row_index=1), tx(20, page=3, row_index=4), tx(25, page=9)]
    for ordered in (rows, rows[::-1], [rows[2], rows[3], rows[0], rows[1]]):
        assert stale_records(ordered, TODAY)["refs"] == [statement_row_ref(rows[2])]


def test_custom_max_age_days():
    assert stale_records([tx(5)], TODAY, max_age_days=5) is None
    assert stale_records([tx(6)], TODAY, max_age_days=5)["age_days"] == 6


# ---- pressure weeks: planned instalment above the likely repayment capacity (P25) in the next 4 weeks ----

MON = date(2026, 12, 21)  # a Monday
REFS = [{"kind": "model", "modelId": "residual_quantile", "version": "0.1", "quantile": "p25", "inputs": [],
         "assumptions": ["x"]}]


def plan(*instalments):
    return [{"week_start": MON + timedelta(weeks=i), "instalment": v} for i, v in enumerate(instalments)]


def caps(*values):
    return {MON + timedelta(weeks=i): v for i, v in enumerate(values)}


def test_no_pressure_no_alert():
    assert pressure_weeks(plan(1000, 1000, 1000, 1000), caps(1000, 2000, 3000, 4000), MON, REFS) is None


def test_pressure_week_alerts_with_both_languages_and_every_week_as_a_fact():
    a = pressure_weeks(plan(145809, 145809, 145809, 145809), caps(200000, 121050, 150000, 99000), MON, REFS)
    assert a["type"] == "pressure_week" and a["triggered_at"] == "2026-12-21"
    assert [w["week_start"] for w in a["weeks"]] == ["2026-12-28", "2027-01-11"]
    assert a["message"]["en"] == ("In 2 of the next 4 weeks the planned instalment (BDT 1,458.09) is above the "
                                  "likely repayment capacity at P25: weeks of 28 Dec, 11 Jan.")
    assert a["message"]["bn"] == ("আগামী ৪ সপ্তাহের ২টিতে পরিকল্পিত কিস্তি (BDT ১,৪৫৮.০৯) সম্ভাব্য পরিশোধ-সামর্থ্যের "
                                  "(P25) চেয়ে বেশি। সপ্তাহ শুরু: ২৮ ডিসেম্বর, ১১ জানুয়ারি।")
    assert a["rule"]["en"] == "Planned instalment above repayment capacity (P25) · window 21 Dec – 17 Jan"
    assert a["facts"][0] == {"en": "Week of 28 Dec: capacity BDT 1,210.50, instalment BDT 1,458.09",
                             "bn": "সপ্তাহ শুরু ২৮ ডিসেম্বর: সামর্থ্য BDT ১,২১০.৫০, কিস্তি BDT ১,৪৫৮.০৯"}
    assert a["refs"] == REFS


def test_only_the_next_four_weeks_count():
    # week 5 is under pressure but outside the actionable horizon; a week already over is ignored
    assert pressure_weeks(plan(100, 100, 100, 100, 900), caps(500, 500, 500, 500, 100), MON, REFS) is None
    late = MON + timedelta(days=8)  # Tuesday of week 2: week 1 is over, week 5 is now in the window
    assert [w["week_start"] for w in pressure_weeks(plan(100, 100, 100, 100, 900), caps(500, 500, 500, 500, 100),
                                                     late, REFS)["weeks"]] == ["2027-01-18"]


def test_weeks_without_a_forecast_are_skipped():
    assert pressure_weeks(plan(900, 900), caps(100), MON - timedelta(weeks=1), REFS)["weeks"] == [
        {"week_start": "2026-12-21", "instalment": 900, "capacity_p25": 100}]


def test_zero_or_negative_capacity_is_pressure():
    a = pressure_weeks(plan(50000), caps(-20000), MON, REFS)
    assert a["message"]["en"].endswith("at P25: week of 21 Dec.")
    assert a["facts"][0]["en"] == "Week of 21 Dec: capacity BDT −200, instalment BDT 500"


def test_no_plan_or_no_refs_stays_silent():
    assert pressure_weeks([], caps(1), MON, REFS) is None
    assert pressure_weeks(plan(900), caps(100), MON, []) is None
