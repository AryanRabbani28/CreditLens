"""Alert rules: plain data in, plain data out.

Each rule returns an alert dict or None: type, triggered_at, message and rule (each {en, bn}; the rule names the
threshold and the data window), facts ({en, bn} each) and refs. An alert always carries at least one source
reference, so a rule with nothing to point at stays silent. Text comes from templates over computed facts; no LLM.
The loan officer decides.
"""

from datetime import date, timedelta

from app.engine.evidence import statement_row_ref
from app.engine.text import bdt, bn, day_month

STALE_DAYS = 14  # ponytail: fixed default, move to lender policy if officers need to tune it
WINDOW_WEEKS = 4  # forecast weeks 1–4 are the actionable horizon


def stale_records(transactions: list[dict], today: date, max_age_days: int = STALE_DAYS) -> dict | None:
    if not transactions:
        return None
    latest = max(transactions, key=lambda t: (t["date"], t["page"], t["row_index"]))
    age = (today - latest["date"]).days
    if age <= max_age_days:
        return None
    return {
        "type": "stale_records", "triggered_at": today.isoformat(), "age_days": age,
        "message": {"en": f"Records last updated {age} days ago. Stale records cannot support a current health assessment.",
                    "bn": bn(f"রেকর্ড {age} দিন আগে শেষ হালনাগাদ হয়েছে। পুরোনো রেকর্ড দিয়ে বর্তমান অবস্থা যাচাই করা যায় না।")},
        "rule": {"en": f"Newest statement row older than {max_age_days} days",
                 "bn": bn(f"সবচেয়ে নতুন স্টেটমেন্ট সারি {max_age_days} দিনের বেশি পুরোনো")},
        "facts": [{"en": f"Newest statement row: {day_month(latest['date'], year=True)}",
                   "bn": f"সবচেয়ে নতুন স্টেটমেন্ট সারি: {day_month(latest['date'], 'bn', year=True)}"}],
        "refs": [statement_row_ref(latest)],
    }


def pressure_weeks(planned: list[dict], capacity: dict[date, int], today: date, refs: list[dict],
                   window_weeks: int = WINDOW_WEEKS) -> dict | None:
    """Weeks in the next `window_weeks` where the planned instalment is above the P25 repayment capacity.

    planned: [{week_start: date (Monday), instalment: paisa}], the schedule agreed in the decision.
    capacity: {week_start: paisa}, P25 business income minus the affordability deductions, from today's forecast.
    A week counts until its Sunday has passed; weeks without a forecast are skipped.
    """
    if not refs:
        return None
    end = today + timedelta(weeks=window_weeks)
    hits = [{"week_start": p["week_start"].isoformat(), "instalment": p["instalment"],
             "capacity_p25": capacity[p["week_start"]]}
            for p in planned
            if p["week_start"] + timedelta(days=6) >= today and p["week_start"] < end
            and p["week_start"] in capacity and p["instalment"] > capacity[p["week_start"]]]
    if not hits:
        return None
    inst = hits[0]["instalment"] if len({h["instalment"] for h in hits}) == 1 else None
    amount = f" ({bdt(inst)})" if inst is not None else ""
    weeks = [date.fromisoformat(h["week_start"]) for h in hits]
    window = f"{day_month(today)} – {day_month(end - timedelta(days=1))}"
    window_bn = f"{day_month(today, 'bn')} – {day_month(end - timedelta(days=1), 'bn')}"
    return {
        "type": "pressure_week", "triggered_at": today.isoformat(), "weeks": hits,
        "message": {
            "en": f"In {len(hits)} of the next {window_weeks} weeks the planned instalment{amount} is above the likely "
                  f"repayment capacity at P25: week{'s' if len(weeks) > 1 else ''} of {', '.join(day_month(w) for w in weeks)}.",
            "bn": bn(f"আগামী {window_weeks} সপ্তাহের {len(hits)}টিতে পরিকল্পিত কিস্তি{amount} সম্ভাব্য পরিশোধ-সামর্থ্যের ")
                  + "(P25) চেয়ে বেশি। সপ্তাহ শুরু: " + ", ".join(day_month(w, "bn") for w in weeks) + "।",
        },
        "rule": {"en": f"Planned instalment above repayment capacity (P25) · window {window}",
                 "bn": f"পরিকল্পিত কিস্তি পরিশোধ-সামর্থ্যের (P25) চেয়ে বেশি · সময়কাল {window_bn}"},
        "facts": [{"en": f"Week of {day_month(w)}: capacity {bdt(h['capacity_p25'])}, instalment {bdt(h['instalment'])}",
                   "bn": f"সপ্তাহ শুরু {day_month(w, 'bn')}: সামর্থ্য {bn(bdt(h['capacity_p25']))}, কিস্তি {bn(bdt(h['instalment']))}"}
                  for w, h in zip(weeks, hits, strict=True)],
        "refs": refs,
    }
