"""Schedule fitter: plain data in, plain data out.

Amounts are integer paisa. Compares the rigid equal-instalment schedule with a fitted one that moves
money between weeks (never past the lender's max shift or minimum instalment) to avoid weeks where the
instalment is above the P25 capacity forecast. Principal, service charge, total repayment and maturity
never change. The loan officer decides.
"""

from datetime import date, timedelta

NO_SCHEDULE = "No schedule within lender limits avoids pressure weeks. Consider reviewing loan size or tenor."


def _give(x, room, left):
    """Add up to room[i] to x[i], largest room first (ties: lower index), until `left` is spent."""
    for i in sorted(range(len(x)), key=lambda i: (-room[i], i)):
        add = min(left, max(room[i], 0))
        x[i] += add
        left -= add
    return left


def _option(kind, x, cap, start, principal, service_charge):
    weeks = [{"week_start": (start + timedelta(days=7 * i)).isoformat(), "instalment": v,
              "capacity_p25": cap[i], "pressure": v > cap[i] or cap[i] <= 0} for i, v in enumerate(x)]
    return {"kind": kind, "weeks": weeks,
            "totals": {"principal": principal, "service_charge": service_charge,
                       "total_repayment": principal + service_charge, "maturity": weeks[-1]["week_start"]},
            "pressure_weeks": sum(w["pressure"] for w in weeks)}


def fit_schedule(*, principal: int, service_charge: int, tenor_weeks: int, start_week: str,
                 capacity_p25: list[int], min_instalment: int, max_shift: int,
                 max_instalment: int | None = None) -> dict:
    n, total = tenor_weeks, principal + service_charge
    cap = capacity_p25[:n]
    base, rem = divmod(total, n)
    rigid = [base] * (n - rem) + [base + 1] * rem
    start = date.fromisoformat(start_week)
    out = {"feasible": False, "rigid": _option("rigid", rigid, cap, start, principal, service_charge),
           "fitted": None,
           "constraints": [f"Each weekly instalment moves at most BDT {max_shift / 100:,.2f} from the equal schedule",
                           f"Each instalment is at least BDT {min_instalment / 100:,.2f}",
                           "Maturity unchanged", "Total repayment unchanged"]}
    if max_instalment is not None:
        out["constraints"].insert(2, f"Each instalment is at most BDT {max_instalment / 100:,.2f}")
    lb = [max(min_instalment, r - max_shift) for r in rigid]
    ub = [r + max_shift if max_instalment is None else min(r + max_shift, max_instalment) for r in rigid]
    # lb > r also catches a minimum above the equal instalment, where no schedule can meet the minimum;
    # ub < r is an equal instalment above the lender maximum. ub >= rigid keeps the total placeable.
    if any(lb[i] > rigid[i] or ub[i] < rigid[i] for i in range(n)):
        return out

    x = list(rigid)
    freed = 0
    for i in range(n):  # take pressure weeks down to capacity, never below the lender minimum
        if x[i] > cap[i]:
            freed += x[i] - max(lb[i], cap[i])
            x[i] = max(lb[i], cap[i])
    freed = _give(x, [min(ub[i], cap[i]) - x[i] for i in range(n)], freed)  # weeks with room under capacity
    if freed:
        # weeks already under pressure take the rest first, since they are already counted
        freed = _give(x, [ub[i] - x[i] if x[i] > cap[i] else 0 for i in range(n)], freed)
    if freed:
        # ponytail: largest headroom first is greedy; it never beats rigid but may not minimise pressure weeks
        _give(x, [ub[i] - x[i] if x[i] <= cap[i] else 0 for i in range(n)], freed)

    out["fitted"] = _option("fitted", x, cap, start, principal, service_charge)
    out["feasible"] = out["fitted"]["pressure_weeks"] == 0
    return out
