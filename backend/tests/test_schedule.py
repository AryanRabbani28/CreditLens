import random

from app.engine.schedule import fit_schedule

START = "2026-12-28"


def run(**over):
    args = {"principal": 1_200_000, "service_charge": 120_000, "tenor_weeks": 12, "start_week": START,
            "capacity_p25": [150_000] * 12, "min_instalment": 10_000, "max_shift": 40_000}
    args.update(over)
    return fit_schedule(**args)


def amounts(option):
    return [w["instalment"] for w in option["weeks"]]


def check_invariants(out, min_instalment, max_shift):
    rigid, fitted = out["rigid"], out["fitted"]
    total = rigid["totals"]["total_repayment"]
    assert sum(amounts(rigid)) == sum(amounts(fitted)) == total
    assert fitted["totals"] == rigid["totals"]
    assert len(fitted["weeks"]) == len(rigid["weeks"])
    for r, f in zip(amounts(rigid), amounts(fitted)):
        assert abs(f - r) <= max_shift
        assert f >= min_instalment
    assert fitted["pressure_weeks"] <= rigid["pressure_weeks"]


def test_plain_case_matches_rigid():
    out = run(capacity_p25=[200_000] * 12)
    assert out["feasible"] is True
    assert amounts(out["fitted"]) == amounts(out["rigid"]) == [110_000] * 12
    assert out["rigid"]["pressure_weeks"] == out["fitted"]["pressure_weeks"] == 0
    assert out["rigid"]["weeks"][0]["week_start"] == START
    assert out["rigid"]["weeks"][1]["week_start"] == "2027-01-04"
    assert out["rigid"]["totals"]["maturity"] == out["fitted"]["totals"]["maturity"] == "2027-03-15"
    assert "Maturity unchanged" in out["constraints"]


def test_pressured_case_improves_but_stays_pressured():
    cap = [150_000] * 12
    cap[1], cap[4], cap[7] = 60_000, 75_000, 75_000
    out = run(capacity_p25=cap)
    assert out["rigid"]["pressure_weeks"] == 3
    assert out["fitted"]["pressure_weeks"] == 1  # week 2 cannot go below 110,000 - 40,000
    assert out["feasible"] is False
    check_invariants(out, 10_000, 40_000)


def test_pressure_removed_when_shift_is_enough():
    cap = [150_000] * 12
    cap[1], cap[4], cap[7] = 75_000, 75_000, 75_000
    out = run(capacity_p25=cap)
    assert out["rigid"]["pressure_weeks"] == 3
    assert out["fitted"]["pressure_weeks"] == 0
    assert out["feasible"] is True
    assert amounts(out["fitted"])[1] == 75_000
    check_invariants(out, 10_000, 40_000)


def test_still_pressured_when_capacity_too_low():
    out = run(capacity_p25=[50_000] * 12)
    assert out["feasible"] is False
    assert out["fitted"] is not None
    assert out["rigid"]["pressure_weeks"] == 12
    assert out["fitted"]["pressure_weeks"] <= 12
    check_invariants(out, 10_000, 40_000)


def test_no_fitted_schedule_when_minimum_above_shift_window():
    out = run(min_instalment=200_000)  # above 110,000 + 40,000
    assert out["fitted"] is None
    assert out["feasible"] is False
    assert out["rigid"]["pressure_weeks"] == 0
    assert len(out["constraints"]) == 4


def test_fitted_never_above_lender_maximum():
    cap = [150_000] * 12
    cap[1] = 75_000  # frees 35,000 that must land somewhere
    out = run(capacity_p25=cap, max_instalment=114_000)  # 11 weeks x 4,000 of room is enough
    assert max(amounts(out["fitted"])) == 114_000
    assert out["fitted"]["pressure_weeks"] == 0
    assert "Each instalment is at most BDT 1,140.00" in out["constraints"]
    check_invariants(out, 10_000, 40_000)


def test_no_fitted_schedule_when_equal_instalment_above_maximum():
    out = run(max_instalment=100_000)  # equal instalment is 110,000
    assert out["fitted"] is None
    assert out["feasible"] is False


def test_remainder_goes_to_last_weeks():
    out = run(principal=1_000_000, service_charge=3, capacity_p25=[200_000] * 12)
    weeks = amounts(out["rigid"])
    assert sum(weeks) == 1_000_003
    assert weeks == [83_333] * 5 + [83_334] * 7


def test_random_invariants():
    rng = random.Random(0)
    for _ in range(200):
        n = rng.randint(4, 26)
        principal = rng.randint(100_000, 5_000_000)
        charge = rng.randint(0, principal // 5)
        base = (principal + charge) // n
        min_instalment, max_shift = rng.randint(1, base), rng.randint(0, 60_000)
        cap = [rng.randint(-10_000, 2 * base) for _ in range(n)]
        max_instalment = rng.choice([None, base + rng.randint(1, 60_000)])
        out = run(principal=principal, service_charge=charge, tenor_weeks=n, capacity_p25=cap,
                  min_instalment=min_instalment, max_shift=max_shift, max_instalment=max_instalment)
        check_invariants(out, min_instalment, max_shift)
        if max_instalment is not None:
            assert max(amounts(out["fitted"])) <= max_instalment
        assert out["feasible"] == (out["fitted"]["pressure_weeks"] == 0)
