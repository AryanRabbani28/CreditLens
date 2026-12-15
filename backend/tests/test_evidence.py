from datetime import date, timedelta

from app.engine.evidence import (
    evidence_map,
    monthly_remittances,
    observed_instalments,
    weekly_mean,
    weekly_series,
)

MON = date(2026, 6, 15)
assert MON.weekday() == 0


def tx(d, amount=100, category="business_income", direction="in", description="Payment | X", row=0):
    return {"date": d, "amount_paisa": amount, "direction": direction, "category": category,
            "description": description, "document_id": "d1", "page": 1, "row_index": row,
            "bbox": (1.0, 2.0, 3.0, 4.0)}


def anchor(first, last):
    """Two other-category rows pinning the date range."""
    return [tx(first, category="other", direction="out", row=90), tx(last, category="other", direction="out", row=91)]


def test_weekly_series_complete_weeks_only_and_zero_weeks():
    # range Wed 06-17 .. Tue 07-07: first Monday 06-22, last Sunday 07-05 -> weeks 06-22 and 06-29
    txs = anchor(date(2026, 6, 17), date(2026, 7, 7)) + [
        tx(date(2026, 6, 17), 999),  # partial first week, excluded
        tx(date(2026, 6, 22), 100), tx(date(2026, 6, 28), 50),  # Mon and Sun of week 1
        tx(date(2026, 7, 6), 777),  # partial last week, excluded
        tx(date(2026, 6, 24), 5, direction="out"),  # wrong direction
        tx(date(2026, 6, 24), 5, category="household_expense"),  # wrong category
    ]
    assert weekly_series(txs) == [(date(2026, 6, 22), 150), (date(2026, 6, 29), 0)]


def test_weekly_series_boundaries_and_empty():
    assert weekly_series([]) == []
    # exactly Monday..Sunday is one complete week
    assert weekly_series([tx(MON, 10), tx(MON + timedelta(6), 5)]) == [(MON, 15)]
    # Monday..Saturday is not
    assert weekly_series([tx(MON, 10), tx(MON + timedelta(5), 5)]) == []
    # range pinned by rows of other categories still counts
    assert weekly_series(anchor(MON, MON + timedelta(13))) == [(MON, 0), (MON + timedelta(7), 0)]


def test_weekly_mean_last_weeks_and_refs():
    txs = anchor(MON, MON + timedelta(7 * 10 - 1))  # 10 complete weeks
    txs += [tx(MON, 1000, row=1),  # week 1, outside the last 8
            tx(MON + timedelta(14), 300, row=2),  # week 3, inside
            tx(MON + timedelta(63), 500, row=3)]  # week 10, inside
    m = weekly_mean(txs, "business_income", "in")
    assert m["paisa"] == round(800 / 8) == 100
    assert [r["rowIndex"] for r in m["refs"]] == [2, 3]
    assert m["refs"][0] == {"kind": "statement_row", "documentId": "d1", "page": 1, "rowIndex": 2,
                            "bbox": [1.0, 2.0, 3.0, 4.0]}


def test_weekly_mean_fewer_weeks_than_window_and_none_cases():
    txs = anchor(MON, MON + timedelta(13)) + [tx(MON, 300)]  # 2 complete weeks
    assert weekly_mean(txs, "business_income", "in")["paisa"] == 150
    assert weekly_mean(txs, "household_expense", "out") is None  # no matching rows
    assert weekly_mean([tx(MON), tx(MON + timedelta(3))], "business_income", "in") is None  # no complete week
    assert weekly_mean([], "business_income", "in") is None
    only_outside = anchor(MON, MON + timedelta(7 * 10 - 1)) + [tx(MON, 1000)]
    assert weekly_mean(only_outside, "business_income", "in") is None  # match is before the last 8 weeks


def rem(d, amount, row=0, direction="in"):
    return tx(d, amount, category="transfer_in", direction=direction, description="Remittance Received | X", row=row)


def test_monthly_remittances_complete_months_oldest_first():
    txs = [
        rem(date(2026, 8, 20), 100, 1), rem(date(2026, 9, 1), 200, 2), rem(date(2026, 9, 30), 50, 3),
        rem(date(2026, 11, 5), 400, 4),
        rem(date(2026, 12, 3), 999, 5),  # December is not complete
        rem(date(2026, 10, 5), 70, 6, direction="out"),  # wrong direction
        tx(date(2026, 10, 6), 70, category="transfer_in", description="Send Money | X", row=7),  # not a remittance
        *anchor(date(2026, 8, 1), date(2026, 12, 14)),
    ]
    months, refs = monthly_remittances(txs)
    assert months == [100, 250, 0, 400]  # Aug, Sep, Oct, Nov
    assert [r["rowIndex"] for r in refs] == [1, 2, 3, 4]
    assert refs[0]["kind"] == "statement_row"


def test_monthly_remittances_month_end_is_complete():
    txs = [rem(date(2026, 11, 10), 100, 1), *anchor(date(2026, 8, 1), date(2026, 11, 30))]
    assert monthly_remittances(txs)[0] == [0, 0, 0, 100]  # Nov 30 is the last day: November counts
    txs = [rem(date(2026, 11, 10), 100, 1), *anchor(date(2026, 8, 1), date(2026, 11, 29))]
    assert monthly_remittances(txs) == ([0, 0, 0, 0], [])  # Nov 29: November is incomplete, Jul-Oct counted
    assert monthly_remittances([]) == ([], [])


def test_observed_instalments():
    txs = anchor(MON, MON + timedelta(7 * 10 - 1)) + [
        tx(MON, 5000, category="loan_repayment", direction="out", row=1),  # before the last 8 weeks
        tx(MON + timedelta(21), 1200, category="loan_repayment", direction="out", row=2),
        tx(MON + timedelta(42), 1200, category="loan_repayment", direction="out", row=3),
        tx(MON + timedelta(43), 1200, category="loan_repayment", direction="in", row=4),  # disbursement-ish
    ]
    [line] = observed_instalments(txs, has_declared_obligations=False)
    assert line["lender"] == "Observed lender payments"
    assert line["weekly_paisa"] == round(2400 / 8) == 300
    assert [r["rowIndex"] for r in line["refs"]] == [2, 3]
    assert observed_instalments(txs, has_declared_obligations=True) == []
    assert observed_instalments(anchor(MON, MON + timedelta(13)), has_declared_obligations=False) == []


def decl(kind, amount, frequency="monthly", i=1):
    return {"id": f"dc{i}", "kind": kind, "amount": amount, "frequency": frequency,
            "declared_by": "officer", "declared_at": "2026-06-01T00:00:00+00:00"}


def four_weeks(incomes):
    """Complete weeks from MON, one business_income row per week (row i), plus an outflow in week 1."""
    txs = anchor(MON, MON + timedelta(7 * len(incomes) - 1))
    txs += [tx(MON + timedelta(7 * i), v, row=i + 1) for i, v in enumerate(incomes)]
    return txs


def test_evidence_map_weekly_sums_refs_and_edge_weeks():
    # Wed 06-17 .. Tue 07-07 -> complete weeks 06-22 and 06-29 only
    txs = anchor(date(2026, 6, 17), date(2026, 7, 7)) + [
        tx(date(2026, 6, 17), 999, row=1),  # partial first week
        tx(date(2026, 6, 22), 100, row=2), tx(date(2026, 6, 28), 50, row=3),
        tx(date(2026, 6, 23), 30, category="household_expense", direction="out", row=4),
        tx(date(2026, 7, 6), 777, row=5),  # partial last week
    ]
    em = evidence_map(txs, [])
    assert em["date_from"] == date(2026, 6, 17) and em["date_to"] == date(2026, 7, 7)
    assert em["weeks_of_records"] == 2
    w1, w2 = em["weekly"]
    assert w1["week_start"] == date(2026, 6, 22)
    assert (w1["inflow"]["value"], w1["outflow"]["value"], w1["net"]["value"]) == (150, 30, 120)
    assert w1["inflow"]["unit"] == "BDT" and w1["inflow"]["provenance"] == "observed"
    assert [r["rowIndex"] for r in w1["inflow"]["refs"]] == [2, 3]
    assert [r["rowIndex"] for r in w1["outflow"]["refs"]] == [4]
    assert [r["rowIndex"] for r in w1["net"]["refs"]] == [2, 3, 4]
    assert (w2["inflow"]["value"], w2["outflow"]["value"], w2["net"]["value"]) == (0, 0, 0)


def test_evidence_map_lean_threshold_and_flags():
    # median of [1000, 1000, 1000, 500, 1000] = 1000 -> threshold 800; only 500 is lean
    em = evidence_map(four_weeks([1000, 1000, 1000, 500, 1000]), [])
    assert em["lean_threshold"] == 800
    assert [w["lean"] for w in em["weekly"]] == [False, False, False, True, False]
    s = em["summary"]
    assert s["lean_weeks"]["value"] == 1 and s["lean_weeks"]["unit"] == "weeks"
    assert s["lean_weeks"]["provenance"] == "inferred"
    assert [r["rowIndex"] for r in s["lean_weeks"]["refs"]] == [4]
    assert s["avg_weekly_income"]["value"] == 900 and s["avg_weekly_income"]["provenance"] == "observed"
    assert len(s["avg_weekly_income"]["refs"]) == 5


def test_evidence_map_volatility_known_series():
    # [100, 300]: mean 200, population stdev 100 -> 50.0 %
    s = evidence_map(four_weeks([100, 300]), [])["summary"]
    assert s["volatility"]["value"] == 50.0
    assert s["volatility"]["unit"] == "percent" and s["volatility"]["provenance"] == "inferred"
    assert evidence_map(four_weeks([100]), [])["summary"]["volatility"] is None  # one week
    assert evidence_map(four_weeks([0, 0]), [])["summary"]["volatility"] is None  # mean 0


def test_evidence_map_obligations():
    txs = four_weeks([100] * 10)
    assert evidence_map(txs, [])["summary"]["obligations"] is None
    txs += [tx(MON + timedelta(21), 1200, category="loan_repayment", direction="out", row=50)]
    ob = evidence_map(txs, [])["summary"]["obligations"]
    assert ob["value"] == 150 and ob["provenance"] == "observed" and ob["unit"] == "BDT"
    assert [r["rowIndex"] for r in ob["refs"]] == [50]


def test_evidence_map_empty():
    em = evidence_map([], [])
    assert em["date_from"] is None and em["date_to"] is None and em["weeks_of_records"] == 0
    assert em["weekly"] == [] and em["monthly"] == [] and em["lean_threshold"] is None
    assert em["summary"] == {"avg_weekly_income": None, "volatility": None, "lean_weeks": None,
                             "obligations": None}
    assert em["coverage"] is None


def test_evidence_map_monthly_fully_covered_months_only():
    txs = anchor(date(2026, 6, 20), date(2026, 8, 31)) + [
        tx(date(2026, 6, 25), 900, row=1),  # June starts before the range: excluded
        tx(date(2026, 7, 1), 100, row=2), tx(date(2026, 7, 31), 50, row=3),
        tx(date(2026, 7, 10), 20, category="household_expense", direction="out", row=4),
        tx(date(2026, 8, 5), 10, row=5),
    ]
    monthly = evidence_map(txs, [])["monthly"]
    assert [m["month_start"] for m in monthly] == [date(2026, 7, 1), date(2026, 8, 1)]  # Aug 31 is the last day
    jul = monthly[0]
    assert (jul["inflow"]["value"], jul["outflow"]["value"], jul["net"]["value"]) == (150, 20, 130)
    assert [r["rowIndex"] for r in jul["inflow"]["refs"]] == [2, 3]
    assert "lean" not in jul
    assert [m["month_start"] for m in evidence_map(anchor(date(2026, 6, 20), date(2026, 8, 30)), [])["monthly"]] == [
        date(2026, 7, 1)]  # Aug 30 < Aug 31


def test_evidence_map_coverage_shares():
    txs = four_weeks([1000, 1000])  # observed average 1000 / week
    # 5200 monthly -> round(5200 * 12 / 52) = 1200 / week declared
    em = evidence_map(txs, [decl("other_income", 5200), decl("household_expense", 999, i=2)])
    assert em["coverage"] == {"observed": round(1000 / 2200, 3), "declared": round(1200 / 2200, 3)}
    assert evidence_map(txs, [])["coverage"] == {"observed": 1.0, "declared": 0.0}
    assert evidence_map(four_weeks([0, 0]), [])["coverage"] is None
