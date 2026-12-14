"""Synthetic borrower cash flow. Everything generated here is synthetic and labelled so."""

import math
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


# --- Weekly truth model (S4). Additive: the Profile/WeekPlan code above is replaced by a later slice. ---

ORIGIN = date(2025, 12, 1)  # a Monday; every simulation starts here
CALENDAR_END = date(2027, 3, 29)  # Monday; simulations may not run past the calendar we have dates for

# Festival dates. 2027 Ramadan and Eid al-Fitr are astronomical forecasts.
_FITR = (date(2026, 3, 21), date(2027, 3, 10))
_ADHA = (date(2026, 5, 27),)
_PUJA = (date(2026, 10, 20),)
_RAMADAN = ((date(2026, 2, 19), date(2026, 3, 20)), (date(2027, 2, 8), date(2027, 3, 9)))
_WINTER, _JANUARY, _MONSOON, _FLOOD = (12, 1, 2), (1,), (6, 7, 8, 9), (7, 8)

ARCHETYPES = {  # (weekly sales sigma, flood exposed); all values are guesses (G) to confirm with officers
    "grocery": (0.12, False),
    "tea_stall": (0.15, False),
    "vegetable": (0.25, True),
    "tailor": (0.25, False),
    "poultry": (0.30, True),
    "parlour": (0.30, False),
    "fish": (0.30, True),
    "handicraft": (0.35, False),
}


def _monday(d: date) -> date:
    return d - timedelta(days=d.weekday())


def _is(ws: date, dates) -> bool:
    return any(_monday(d) == ws for d in dates)


def _before(ws: date, dates, n: int) -> bool:
    """True if ws is one of the n weeks immediately before the week of any date."""
    return any(0 < (_monday(d) - ws).days // 7 <= n for d in dates)


def _in_months(ws: date, months) -> bool:
    return sum((ws + timedelta(i)).month in months for i in range(7)) >= 4


def _in_ramadan(ws: date) -> bool:
    inside = any(sum(a <= ws + timedelta(i) <= b for i in range(7)) >= 4 for a, b in _RAMADAN)
    return inside and not _is(ws, _FITR)  # Eid overrides Ramadan


def sales_season(archetype: str, week_start: date) -> float:
    ws = _monday(week_start)
    ram, winter, flood = _in_ramadan(ws), _in_months(ws, _WINTER), _in_months(ws, _FLOOD)
    fitr, adha = _is(ws, _FITR), _is(ws, _ADHA)
    boishakh = (date(ws.year, 4, 14),)
    rules = {
        "tea_stall": [(ram or fitr or adha, 0.5), (winter, 1.15)],
        "vegetable": [(flood, 0.7), (winter, 1.2)],
        "tailor": [
            (_before(ws, _FITR, 3), 2.0), (_before(ws, _ADHA, 2), 1.3),
            (_before(ws, _PUJA, 2), 1.3), (fitr or adha, 0.3),
        ],
        "poultry": [(ram, 1.2), (adha, 0.6)],
        "parlour": [(_before(ws, _FITR + _ADHA, 1), 2.0), (winter, 1.25), (ram, 0.7)],
        "fish": [(flood, 0.6), (adha, 0.6)],
        # baki settled before halkhata day; stand-in until the ledger slice models repayments
        "grocery": [(ram, 1.3), (fitr or adha, 0.7), (_before(ws, boishakh, 2), 1.3)],
        "handicraft": [
            (_before(ws, boishakh, 2) or _before(ws, _FITR + _ADHA, 2), 1.5),
            (_in_months(ws, _MONSOON), 0.8),
        ],
    }[archetype]  # fmt: skip
    return math.prod(factor for applies, factor in rules if applies)


def household_season(week_start: date) -> float:
    ws = _monday(week_start)
    return max(
        1.0,
        1.8 if _is(ws, _FITR) or _before(ws, _FITR, 1) else 1.0,
        1.5 if _is(ws, _ADHA) else 1.0,
        1.15 if _in_ramadan(ws) else 1.0,
    )


@dataclass(frozen=True)
class SimProfile:
    borrower_id: str
    archetype: str  # key of ARCHETYPES
    base_weekly_sales_taka: int
    cost_ratio: float  # business costs / sales
    household_weekly_taka: int  # household spending before seasonal effects
    other_income_weekly_taka: int  # spouse wage, remittance, allowance: household income outside the business
    instalment_taka: int  # existing weekly MFI instalment, 0 = none
    school_children: bool


@dataclass(frozen=True)
class WeekTruth:
    week_start: date
    sales_paisa: int
    business_cost_paisa: int
    other_income_paisa: int
    household_paisa: int
    instalment_paisa: int
    season: float  # sales_season multiplier
    shock: float  # 1.0 = no shock

    @property
    def surplus_paisa(self) -> int:
        return (
            self.sales_paisa - self.business_cost_paisa + self.other_income_paisa
            - self.household_paisa - self.instalment_paisa
        )  # fmt: skip


_PHI = 0.5  # week-to-week persistence of the sales noise


def weekly_truth(p: SimProfile, end: date, seed: int) -> list[WeekTruth]:
    if p.archetype not in ARCHETYPES:
        raise ValueError(f"unknown archetype {p.archetype!r}")
    if end > CALENDAR_END or end <= ORIGIN + timedelta(days=7):
        raise ValueError("end must fall after the first complete week and not past CALENDAR_END")
    sigma, flood_exposed = ARCHETYPES[p.archetype]
    rng = random.Random(f"{seed}:{p.borrower_id}")
    x = sigma * rng.gauss(0, 1)  # stationary start
    # ponytail: independent shocks, no correlation across borrowers in a village; add if officers say floods hit whole branches
    shocks = []  # (start week index, depth, half-life in weeks)
    out = []
    t = 0
    while (ws := ORIGIN + timedelta(weeks=t)) + timedelta(days=7) <= end:
        x = _PHI * x + sigma * math.sqrt(1 - _PHI**2) * rng.gauss(0, 1)
        shocks = [s for s in shocks if s[1] * 0.5 ** ((t - s[0]) / s[2]) >= 0.01]
        medical = 0.0
        if rng.random() < 0.025 * (2 if flood_exposed and _in_months(ws, _FLOOD) else 1):
            shocks.append((t, rng.uniform(0.4, 0.8), rng.uniform(1, 3)))
            if rng.random() < 0.5:  # illness
                medical = rng.uniform(2000, 10000)
        shock = min((1 - d * 0.5 ** ((t - t0) / h) for t0, d, h in shocks), default=1.0)
        season = sales_season(p.archetype, ws)
        sales = round(p.base_weekly_sales_taka * season * shock * math.exp(x - sigma**2 / 2))
        other = round(p.other_income_weekly_taka * rng.uniform(0.9, 1.1))
        household = p.household_weekly_taka * household_season(ws) * rng.uniform(0.95, 1.05) + medical
        if p.school_children and _in_months(ws, _JANUARY) and not _in_months(ws - timedelta(days=7), _JANUARY):
            household += rng.uniform(3000, 6000)  # school admission, first January week
        out.append(
            WeekTruth(
                week_start=ws,
                sales_paisa=sales * 100,
                business_cost_paisa=round(sales * p.cost_ratio) * 100,
                other_income_paisa=other * 100,
                household_paisa=round(household) * 100,
                instalment_paisa=p.instalment_taka * 100,
                season=season,
                shock=shock,
            )
        )
        t += 1
    return out


def total_repayment_ratio(n_weeks: int = 46, annual_rate: float = 0.24) -> float:
    """Total repaid / principal for equal weekly instalments at a declining-balance rate (MRA cap: 24%)."""
    r = annual_rate / 52
    return n_weeks * r / (1 - (1 + r) ** -n_weeks)


def principal_for_instalment(instalment_paisa: int, n_weeks: int = 46, annual_rate: float = 0.24) -> int:
    return round(instalment_paisa * n_weeks / total_repayment_ratio(n_weeks, annual_rate))


CAST_END = date(2026, 12, 21)  # Demo Day; the last complete week is 14-20 Dec 2026
CAST_SEEDS = {  # fixed dev seeds
    "rina": 0, "moriom": 0, "shahana": 0, "nasima": 0,
    "ayesha": 0, "kulsum": 0, "jahanara": 0, "rokeya": 0,
}  # fmt: skip


def cast() -> list[SimProfile]:
    # (id, archetype, base sales, cost ratio, household, other income, instalment, school children)
    spec = [
        ("rina", "tea_stall", 7500, 0.45, 4500, 3000, 1500, False),
        ("moriom", "vegetable", 6000, 0.55, 4500, 3000, 1200, True),
        ("shahana", "tailor", 9000, 0.35, 4500, 3600, 1800, False),
        ("nasima", "poultry", 5000, 0.50, 4000, 3500, 1000, False),
        ("ayesha", "parlour", 11000, 0.30, 5000, 2000, 0, False),
        ("kulsum", "fish", 8000, 0.50, 4500, 5000, 1400, True),
        ("jahanara", "grocery", 36000, 0.82, 5000, 4000, 2000, False),
        ("rokeya", "handicraft", 4500, 0.40, 4000, 2500, 0, False),
    ]
    return [SimProfile(*s) for s in spec]


DEV_SEEDS = range(200)  # tests, tuning, development
EVAL_SEEDS = range(10000, 10200)  # pre-registered; run once at feature freeze for the model card

_WEIGHTS = {
    "grocery": 0.20, "tea_stall": 0.15, "tailor": 0.15, "vegetable": 0.10,
    "fish": 0.10, "poultry": 0.10, "parlour": 0.10, "handicraft": 0.10,
}  # fmt: skip


def sample_profiles(n: int, seed: int) -> list[SimProfile]:
    rng = random.Random(f"population:{seed}")
    defaults = {m.archetype: m for m in cast()}
    archetypes = rng.choices(list(_WEIGHTS), weights=list(_WEIGHTS.values()), k=n)
    out = []
    # ponytail: independent uniform jitter per parameter; correlate sales and household size if officers' answers show it matters.
    for i, archetype in enumerate(archetypes):
        d = defaults[archetype]

        def jitter(value):
            return round(value * rng.uniform(0.7, 1.3) / 50) * 50

        out.append(
            SimProfile(
                borrower_id=f"s{seed}-{i:04d}",
                archetype=archetype,
                base_weekly_sales_taka=jitter(d.base_weekly_sales_taka),
                cost_ratio=round(min(d.cost_ratio * rng.uniform(0.7, 1.3), 0.95), 2),
                household_weekly_taka=jitter(d.household_weekly_taka),
                other_income_weekly_taka=jitter(d.other_income_weekly_taka),
                instalment_taka=0 if rng.random() < 0.3 else round(rng.uniform(1000, 2000) / 50) * 50,
                school_children=rng.random() < 0.5,
            )
        )
    return out
