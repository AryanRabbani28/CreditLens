"""Synthetic borrower cash flow. Everything generated here is synthetic and labelled so."""

import random
from dataclasses import dataclass
from datetime import date, timedelta

_DESCRIPTIONS = {
    "business_income": "Payment received",
    "business_expense": "Send Money to supplier",
    "household_expense": "Payment to shop",
    "loan_repayment": "NGO instalment",
    "loan_disbursement": "Loan disbursement",
}


@dataclass(frozen=True)
class Profile:
    borrower_id: str
    occupation: str
    base_weekly_income_taka: int
    business_cost_ratio: float
    household_weekly_taka: int
    instalment_taka: int  # weekly NGO instalment, 0 = none
    market_days: tuple[int, ...]  # weekday ints, 0=Mon
    lean_weeks: tuple[int, ...]  # 0-based week indexes
    festival_week: int | None = None


@dataclass(frozen=True)
class WeekPlan:
    week_start: date
    income_paisa: int
    business_expense_paisa: int
    household_paisa: int
    instalment_paisa: int
    lean: bool


def plan_weeks(profile: Profile, start: date, weeks: int, seed: int) -> list[WeekPlan]:
    if start.weekday() != 0:
        raise ValueError("start must be a Monday")
    if weeks < 1:
        raise ValueError("weeks must be >= 1")
    rng = random.Random(seed)
    plan = []
    for i in range(weeks):
        festival = i == profile.festival_week
        lean_week = i in profile.lean_weeks
        multiplier = 0.6 if festival else rng.uniform(0.45, 0.65) if lean_week else 1.0
        income = round(profile.base_weekly_income_taka * multiplier * rng.uniform(0.92, 1.08))
        household = profile.household_weekly_taka * rng.uniform(0.95, 1.05) * (1.5 if festival else 1)
        plan.append(
            WeekPlan(
                week_start=start + timedelta(weeks=i),
                income_paisa=income * 100,
                business_expense_paisa=round(income * profile.business_cost_ratio) * 100,
                household_paisa=round(household) * 100,
                instalment_paisa=profile.instalment_taka * 100,
                lean=lean_week or festival,
            )
        )
    return plan


def _split(total: int, parts: int, rng: random.Random) -> list[int]:
    """Split total paisa into `parts` positive amounts that sum exactly."""
    weights = [rng.uniform(0.5, 1.5) for _ in range(parts)]
    amounts = [int(total * w / sum(weights)) for w in weights[:-1]]
    return amounts + [total - sum(amounts)]


def to_transactions(profile: Profile, plan: list[WeekPlan], seed: int) -> list[dict]:
    rng = random.Random(seed)
    rows = []  # (date, description, amount_paisa, direction, category)

    def add(day, category, amount, direction):
        rows.append((day.isoformat(), _DESCRIPTIONS[category], amount, direction, category))

    for i, week in enumerate(plan):
        ws = week.week_start
        days = sorted(profile.market_days)
        if i == 0 and profile.instalment_taka > 0:
            add(ws, "loan_disbursement", profile.instalment_taka * 46 * 100, "in")
        for day, amount in zip(days, _split(week.income_paisa, len(days), rng)):
            add(ws + timedelta(days=day), "business_income", amount, "in")
        for amount in _split(week.business_expense_paisa, rng.randint(1, 2), rng):
            add(ws + timedelta(days=rng.randint(0, 6)), "business_expense", amount, "out")
        for amount in _split(week.household_paisa, rng.randint(2, 3), rng):
            add(ws + timedelta(days=rng.randint(0, 6)), "household_expense", amount, "out")
        if week.instalment_paisa > 0:
            add(ws + timedelta(days=days[0]), "loan_repayment", week.instalment_paisa, "out")

    rows.sort(key=lambda r: r[0])  # stable: keeps generation order within a day
    return [
        {
            "id": f"{profile.borrower_id}-{n:04d}",
            "date": d,
            "description": desc,
            "amount_paisa": amount,
            "direction": direction,
            "category": category,
            "provenance": "observed",
            "synthetic": True,
        }
        for n, (d, desc, amount, direction, category) in enumerate(rows)
    ]


def demo_profiles() -> list[Profile]:
    # (id, occupation, weekly income, cost ratio, household, instalment, market days, lean, festival)
    spec = [
        ("rina", "Tea-stall owner", 7500, 0.45, 2800, 1500, (0, 2, 4), (3, 9), 12),
        ("moriom", "Vegetable vendor", 6000, 0.55, 2500, 1200, (1, 4), (5, 6, 11), None),
        ("shahana", "Tailor", 9000, 0.35, 3200, 1800, (0, 3), (7,), 13),
        ("nasima", "Poultry rearing", 5000, 0.5, 2200, 1000, (2, 5), (2, 8), None),
        ("ayesha", "Beauty parlour", 11000, 0.3, 3500, 0, (1, 3, 5), (6, 10), 12),
        ("kulsum", "Fish seller", 8000, 0.6, 2900, 1400, (0, 2, 4), (4, 10, 11), None),
        ("jahanara", "Grocery (mudi dokan)", 12000, 0.65, 3800, 2000, (0, 1, 3, 5), (8,), None),
        ("rokeya", "Handicrafts", 4500, 0.4, 2000, 0, (4, 5), (1, 7, 12), None),
    ]
    return [Profile(*s) for s in spec]
