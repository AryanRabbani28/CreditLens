from app.engine.affordability import INSUFFICIENT, Policy, affordability

TK = 100  # paisa per taka
REF = {"kind": "statement_row", "documentId": "d1", "page": 1, "rowIndex": 3, "bbox": [0, 0, 1, 1]}


def decl(id, kind, amount, frequency="weekly", **extra):
    return {"id": id, "kind": kind, "amount": amount * TK, "frequency": frequency,
            "declared_by": "borrower", "declared_at": "2026-12-01", **extra}


def forecast(*p25):
    return [{"horizon": i + 1, "p25": v * TK} for i, v in enumerate(p25)]


def run(**over):
    """Demo borrower: P25 mean 12000, other income 2000, observed business 4000,
    declared household 5250, observed ASA instalment 1500 (all taka per week)."""
    args = {
        "history_weeks": 20,
        "forecast": forecast(12000, 11600, 12400, 12000),
        "declarations": [decl("d-oi", "other_income", 2000, earner="spouse"),
                         decl("d-hh", "household_expense", 5250)],
        "observed_business_expense_weekly": {"paisa": 4000 * TK, "refs": [REF]},
        "observed_instalments": [{"lender": "ASA", "weekly_paisa": 1500 * TK, "refs": [REF]}],
    }
    args.update(over)
    return affordability(**args)


def steps(out):
    return {s["key"]: s for s in out["steps"]}


def val(out, key):
    return steps(out)[key]["value"]["value"]


def test_demo_numbers():
    out = run()
    assert out["status"] == "ok"
    assert [s["key"] for s in out["steps"]] == [
        "income", "other_income", "business", "household", "instalments",
        "buffer", "remaining", "cap", "recommended"]
    assert [s["kind"] for s in out["steps"]] == [
        "start", "plus", "minus", "minus", "minus", "minus", "subtotal", "cap", "result"]
    assert {k: s["value"]["value"] for k, s in steps(out).items()} == {
        "income": 1200000, "other_income": 200000, "business": -400000, "household": -525000,
        "instalments": -150000, "buffer": -175000, "remaining": 150000, "cap": 210000,
        "recommended": 150000}
    assert {k: s["value"]["provenance"] for k, s in steps(out).items()} == {
        "income": "forecast", "other_income": "declared", "business": "observed",
        "household": "declared", "instalments": "observed", "buffer": "inferred",
        "remaining": "forecast", "cap": "inferred", "recommended": "forecast"}
    assert out["recommended_max_instalment"] == steps(out)["recommended"]["value"]
    assert steps(out)["instalments"]["note"] == "Not declared by the borrower"
    assert steps(out)["buffer"]["note"] == "Lender policy: 12.5% of income"
    assert steps(out)["cap"]["note"] == "15% of conservative income"


def test_each_missing_reason():
    cases = {
        "Fewer than 8 weeks of records": {"history_weeks": 7},
        "No household expense declaration": {"declarations": []},
        "No business expense record or declaration": {"observed_business_expense_weekly": None},
        "No forecast for the next 4 weeks": {"forecast": forecast(12000, 11600, 12400)},
    }
    for reason, over in cases.items():
        out = run(**over)
        assert out["status"] == "insufficient_evidence"
        assert out["missing"] == [reason]
        assert out["message"] == INSUFFICIENT == "Insufficient evidence to estimate repayment capacity."
        assert "steps" not in out


def test_all_missing_in_order():
    out = run(history_weeks=3, declarations=[], observed_business_expense_weekly=None, forecast=[])
    assert out["missing"] == [
        "Fewer than 8 weeks of records",
        "No household expense declaration",
        "No business expense record or declaration",
        "No forecast for the next 4 weeks",
    ]
    assert out["policy_version"] == "default-1"
    assert set(out) == {"status", "message", "missing", "policy_version"}


def test_business_declared_monthly_beats_smaller_observed():
    monthly = {**decl("d-b", "business_expense", 0, "monthly"), "amount": 1733333}  # 17,333.33 taka
    out = run(declarations=[decl("d-hh", "household_expense", 5250), monthly],
              observed_business_expense_weekly={"paisa": 3500 * TK, "refs": [REF]})
    assert val(out, "business") == -400000  # not 750000
    assert steps(out)["business"]["value"]["provenance"] == "declared"
    assert steps(out)["business"]["value"]["refs"][0]["declarationId"] == "d-b"
    assert steps(out)["business"]["note"] == "Larger of observed and declared; not added together"


def test_business_observed_larger_wins():
    monthly = {**decl("d-b", "business_expense", 0, "monthly"), "amount": 1733333}
    out = run(declarations=[decl("d-hh", "household_expense", 5250), monthly],
              observed_business_expense_weekly={"paisa": 5000 * TK, "refs": [REF]})
    assert val(out, "business") == -500000
    assert steps(out)["business"]["value"]["provenance"] == "observed"


def test_household_under_declared():
    out = run(observed_household_expense_weekly={"paisa": 6000 * TK, "refs": [REF]})
    assert val(out, "household") == -600000
    assert steps(out)["household"]["value"]["provenance"] == "observed"
    assert steps(out)["household"]["note"] == "Observed household spending is above the declaration"
    smaller = run(observed_household_expense_weekly={"paisa": 100, "refs": [REF]})
    assert val(smaller, "household") == -525000
    assert "note" not in steps(smaller)["household"] or "above" not in steps(smaller)["household"]["note"]


def test_same_lender_counted_once_at_larger_amount():
    out = run(
        declarations=[decl("d-hh", "household_expense", 5250), decl("d-o", "obligation", 1000, lender="BRAC")],
        observed_instalments=[{"lender": " brac ", "weekly_paisa": 1200 * TK, "refs": [REF]}])
    assert val(out, "instalments") == -120000
    assert steps(out)["instalments"]["value"]["provenance"] == "observed"
    assert len(out["instalment_lines"]) == 1
    assert out["instalment_lines"][0]["weekly_paisa"] == 120000


def test_declared_larger_than_observed_for_same_lender():
    out = run(
        declarations=[decl("d-hh", "household_expense", 5250), decl("d-o", "obligation", 2000, lender="BRAC")],
        observed_instalments=[{"lender": "BRAC", "weekly_paisa": 1200 * TK, "refs": [REF]}])
    assert val(out, "instalments") == -200000
    assert out["instalment_lines"][0]["provenance"] == "declared"


def _renewal(remaining, until=3):
    return run(
        declarations=[decl("d-hh", "household_expense", 5250),
                      decl("d-o", "obligation", 1000, lender="BRAC", remaining_instalments=remaining)],
        observed_instalments=[{"lender": "brac", "weekly_paisa": 1000 * TK, "refs": [REF]}],
        weeks_until_new_loan=until)


def test_renewal_excludes_loan_ending_before_new_loan():
    out = _renewal(2)
    assert val(out, "instalments") == 0
    [line] = out["instalment_lines"]
    assert line["excluded"] is True and line["reason"]
    assert val(out, "remaining") == 1200000 - 400000 - 525000 - 150000  # no instalment subtracted


def test_renewal_keeps_loan_still_running():
    out = _renewal(5)
    assert val(out, "instalments") == -100000
    assert out["instalment_lines"][0]["excluded"] is False


def test_renewal_monthly_remaining_converted_to_weeks():
    # 1 monthly instalment left = ceil(52/12) = 5 weeks of cover
    def excluded(until):
        out = run(
            declarations=[decl("d-hh", "household_expense", 5250),
                          decl("d-o", "obligation", 4000, "monthly", lender="BRAC", remaining_instalments=1)],
            observed_instalments=[], weeks_until_new_loan=until)
        return out["instalment_lines"][0]["excluded"]

    assert [excluded(4), excluded(5), excluded(6)] == [False, False, True]


def test_obligations_without_lender_are_separate_lines():
    out = run(
        declarations=[decl("d-hh", "household_expense", 5250),
                      decl("d-o1", "obligation", 500), decl("d-o2", "obligation", 700)],
        observed_instalments=[])
    assert len(out["instalment_lines"]) == 2
    assert val(out, "instalments") == -120000


def test_remittances_counted_at_smallest_nonzero_month():
    refs = [{**REF, "rowIndex": 9}]
    out = run(remittance_monthly_paisa=[0, 3000 * TK, 2500 * TK, 4000 * TK], remittance_refs=refs)
    assert val(out, "remittances") == round(250000 * 12 / 52) == 57692
    assert steps(out)["remittances"]["value"]["provenance"] == "observed"
    assert steps(out)["remittances"]["value"]["refs"] == refs
    assert steps(out)["remittances"]["note"] == "Received in 3 of the last 4 months; smallest month used"
    assert [s["key"] for s in out["steps"]][:3] == ["income", "other_income", "remittances"]


def test_remittances_not_counted_when_irregular_or_incomplete():
    for months in ([0, 0, 3000 * TK, 3000 * TK], [3000 * TK] * 3, []):
        out = run(remittance_monthly_paisa=months, remittance_refs=[REF])
        assert "remittances" not in steps(out)


def test_other_income_absent_when_none_declared():
    out = run(declarations=[decl("d-hh", "household_expense", 5250)])
    assert "other_income" not in steps(out)


def test_monthly_other_income_normalised_to_weekly():
    out = run(declarations=[decl("d-hh", "household_expense", 5250),
                            {**decl("d-oi", "other_income", 0, "monthly"), "amount": 866600}])
    assert val(out, "other_income") == round(866600 * 12 / 52) == 199985


def test_negative_remaining_gives_zero_recommendation():
    out = run(declarations=[decl("d-hh", "household_expense", 20000)])
    assert val(out, "remaining") < 0
    assert val(out, "recommended") == 0
    assert steps(out)["recommended"]["note"] == "No capacity left after expenses and buffer"


def test_cap_binds_when_remaining_is_larger():
    out = run(declarations=[decl("d-hh", "household_expense", 2000)])
    assert val(out, "remaining") == 1200000 - 400000 - 200000 - 150000 - 150000 == 300000
    assert val(out, "remaining") > val(out, "cap") == 180000
    assert val(out, "recommended") == 180000


def test_absolute_cap_lower_than_pct_cap_is_used():
    out = run(declarations=[decl("d-hh", "household_expense", 2000)], policy=Policy(cap_abs_paisa=100000))
    assert val(out, "cap") == 100000
    assert val(out, "recommended") == 100000
    assert steps(out)["cap"]["note"] == "15% of conservative income or the absolute cap, whichever is smaller"


def test_remaining_and_recommended_carry_flattened_model_ref():
    out = run()
    ref = steps(out)["recommended"]["value"]["refs"][0]
    assert steps(out)["remaining"]["value"]["refs"] == steps(out)["recommended"]["value"]["refs"]
    assert ref["kind"] == "model" and ref["modelId"] == "affordability" and ref["version"] == "1"
    kinds = {r["kind"] for r in ref["inputs"]}
    assert kinds == {"model", "declaration", "statement_row"}
    assert ref["assumptions"] == ["Lender policy: 12.5% of income", "15% of conservative income"]


def test_every_step_has_provenance_and_refs():
    for out in (run(), run(remittance_monthly_paisa=[1, 1, 1, 1], remittance_refs=[REF])):
        for s in out["steps"]:
            assert s["value"]["provenance"] in {"observed", "declared", "inferred", "forecast"}
            assert s["value"]["refs"], s["key"]
            assert s["value"]["unit"] == "BDT"


def test_no_banned_phrases_in_output():
    text = repr(run()).lower() + repr(run(history_weeks=1)).lower()
    for banned in ("score", "creditworth", "default", "risk"):
        assert banned not in text.replace("default-1", "")


def _remit_run(monthly, declared_amount, **kw):
    return run(
        declarations=[decl("d-oi", "other_income", 2000, earner="spouse"),
                      decl("d-hh", "household_expense", 5250),
                      decl("d-rm", "other_income", declared_amount, earner="parent", source="remittance")],
        remittance_monthly_paisa=monthly, remittance_refs=[REF], **kw)


def test_declared_remittance_not_added_to_observed_remittances():
    observed = round(250000 * 12 / 52)  # smallest month 2500 taka -> 57692 paisa a week
    out = _remit_run([0, 3000 * TK, 2500 * TK, 4000 * TK], 100)  # declared 100 taka/week is smaller
    assert val(out, "remittances") == observed
    assert val(out, "other_income") == 200000  # declared remittance removed from other income
    assert steps(out)["remittances"]["value"]["provenance"] == "observed"
    assert steps(out)["remittances"]["value"]["refs"] == [REF]
    assert steps(out)["remittances"]["note"] == "Larger of observed and declared remittances; not added together"


def test_declared_remittance_larger_than_observed_wins_not_summed():
    out = _remit_run([0, 3000 * TK, 2500 * TK, 4000 * TK], 1000)
    assert val(out, "remittances") == 100000
    assert val(out, "other_income") == 200000
    s = steps(out)["remittances"]["value"]
    assert s["provenance"] == "declared" and [r["declarationId"] for r in s["refs"]] == ["d-rm"]
    assert val(out, "remaining") == 1500000 - 400000 - 525000 - 150000 - 187500 == 237500  # remittance counted once


def test_declared_remittance_tie_goes_to_observed():
    observed = round(250000 * 12 / 52)
    out = run(declarations=[decl("d-hh", "household_expense", 5250),
                            {**decl("d-rm", "other_income", 0, source="remittance", earner="other"), "amount": observed}],
              remittance_monthly_paisa=[0, 3000 * TK, 2500 * TK, 4000 * TK], remittance_refs=[REF])
    assert steps(out)["remittances"]["value"]["provenance"] == "observed"
    assert "other_income" not in steps(out)


def test_declared_remittance_stays_in_other_income_when_observed_not_counted():
    out = _remit_run([0, 0, 3000 * TK, 3000 * TK], 1000)
    assert "remittances" not in steps(out)
    assert val(out, "other_income") == 300000  # 2000 + 1000, as before
    assert {r["declarationId"] for r in steps(out)["other_income"]["value"]["refs"]} == {"d-oi", "d-rm"}


def test_other_income_without_source_unaffected_by_observed_remittances():
    out = run(remittance_monthly_paisa=[0, 3000 * TK, 2500 * TK, 4000 * TK], remittance_refs=[REF])
    assert val(out, "other_income") == 200000
    assert steps(out)["remittances"]["note"] == "Received in 3 of the last 4 months; smallest month used"
