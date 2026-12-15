"""Affordability engine: plain data in, plain data out.

Amounts are integer paisa. Values carry unit "BDT"; the router converts paisa to taka at the
API boundary. Estimated capacity only: the loan officer decides.
"""

from dataclasses import dataclass
from math import ceil

INSUFFICIENT = "Insufficient evidence to estimate repayment capacity."
MIN_HISTORY_WEEKS = 8


@dataclass(frozen=True)
class Policy:
    version: str = "default-1"
    buffer_pct: float = 0.125  # safety buffer, share of conservative household income
    cap_pct: float = 0.15  # lender cap, share of conservative household income
    cap_abs_paisa: int | None = None  # optional absolute cap; the cap is the smaller of the two


def weekly_amount(d):
    return d["amount"] if d["frequency"] == "weekly" else round(d["amount"] * 12 / 52)


def _ref(d):
    return {"kind": "declaration", "declarationId": d["id"], "declaredBy": d["declared_by"],
            "declaredAt": d["declared_at"]}


def _larger(observed, decls):
    """Larger of observed and declared weekly amounts, never their sum."""
    declared = sum(weekly_amount(d) for d in decls)
    if observed is not None and observed["paisa"] >= declared:
        return observed["paisa"], "observed", list(observed["refs"]), bool(decls)
    return declared, "declared", [_ref(d) for d in decls], observed is not None


def _remaining_weeks(d):
    n = d.get("remaining_instalments")
    if n is None:
        return None
    return n if d["frequency"] == "weekly" else ceil(n * 52 / 12)


def _instalments(declarations, observed, weeks_until_new_loan):
    groups = {}
    for d in declarations:
        if d["kind"] == "obligation":
            key = d["lender"].casefold().strip() if d.get("lender") else d["id"]
            g = groups.setdefault(key, {"lender": d.get("lender") or d["id"], "decls": [], "obs": 0, "obs_refs": []})
            g["decls"].append(d)
    for o in observed:
        g = groups.setdefault(o["lender"].casefold().strip(),
                              {"lender": o["lender"], "decls": [], "obs": 0, "obs_refs": []})
        g["obs"] += o["weekly_paisa"]
        g["obs_refs"] += o["refs"]
    lines, refs, counted = [], [], []
    for g in groups.values():
        live = [d for d in g["decls"]
                if _remaining_weeks(d) is None or _remaining_weeks(d) >= weeks_until_new_loan]
        excluded = bool(g["decls"]) and not live
        declared = sum(weekly_amount(d) for d in (g["decls"] if excluded else live))
        obs = g["obs"] if g["obs_refs"] else None
        prov = "observed" if obs is not None and obs >= declared else "declared"
        line = {"lender": g["lender"], "weekly_paisa": max(declared, obs or 0), "provenance": prov,
                "excluded": excluded}
        if excluded:
            line["reason"] = "Loan ends before the new loan starts"
        else:
            refs += [_ref(d) for d in live] + g["obs_refs"]
            counted.append((line, bool(g["decls"])))
        lines.append(line)
    total = sum(line["weekly_paisa"] for line, _ in counted)
    return total, lines, refs, counted


def affordability(
    *,
    history_weeks: int,
    forecast: list[dict],
    declarations: list[dict],
    observed_business_expense_weekly: dict | None = None,
    observed_household_expense_weekly: dict | None = None,
    observed_instalments: list[dict] = (),
    remittance_monthly_paisa: list[int] = (),
    remittance_refs: list[dict] = (),
    weeks_until_new_loan: int = 1,
    policy: Policy = Policy(),
) -> dict:
    of = lambda kind: [d for d in declarations if d["kind"] == kind]
    p25 = {p["horizon"]: p["p25"] for p in forecast if 1 <= p["horizon"] <= 4}

    missing = []
    if history_weeks < MIN_HISTORY_WEEKS:
        missing.append("Fewer than 8 weeks of records")
    if not of("household_expense"):
        missing.append("No household expense declaration")
    if observed_business_expense_weekly is None and not of("business_expense"):
        missing.append("No business expense record or declaration")
    if len(p25) < 4:
        missing.append("No forecast for the next 4 weeks")
    if missing:
        return {"status": "insufficient_evidence", "message": INSUFFICIENT, "missing": missing,
                "policy_version": policy.version}

    steps = []

    def add(key, label, kind, value, provenance, refs, note=None):
        v = {"value": value, "unit": "BDT", "provenance": provenance, "refs": refs}
        steps.append({"key": key, "label": label, "kind": kind, "value": v, **({"note": note} if note else {})})

    income = round(sum(p25.values()) / 4)
    add("income", "Conservative business income (P25)", "start", income, "forecast",
        [{"kind": "model", "modelId": "residual_quantile", "version": "0.1", "quantile": "p25", "inputs": [],
          "assumptions": ["Average P25 of weekly business income, weeks 1–4"]}], "Average P25, weeks 1–4")

    other = of("other_income")
    observed_remit = None
    if len(remittance_monthly_paisa) == 4 and sum(m > 0 for m in remittance_monthly_paisa) >= 3:
        n = sum(m > 0 for m in remittance_monthly_paisa)
        observed_remit = {"paisa": round(min(m for m in remittance_monthly_paisa if m > 0) * 12 / 52),
                          "refs": list(remittance_refs), "n": n}
    # Declared remittances leave other income only when the remittances step takes their place.
    decl_remit = [d for d in other if d.get("source") == "remittance"] if observed_remit else []
    other = [d for d in other if d not in decl_remit]
    other_weekly = sum(weekly_amount(d) for d in other)
    if other_weekly:
        add("other_income", "Other household income", "plus", other_weekly, "declared", [_ref(d) for d in other])

    remit = 0
    if observed_remit:
        remit, r_prov, r_refs, _ = _larger(observed_remit, decl_remit)
        add("remittances", "Regular remittances", "plus", remit, r_prov, r_refs,
            "Larger of observed and declared remittances; not added together" if decl_remit
            else f"Received in {observed_remit['n']} of the last 4 months; smallest month used")

    b, b_prov, b_refs, b_both = _larger(observed_business_expense_weekly, of("business_expense"))
    add("business", "Business expenses", "minus", -b, b_prov, b_refs,
        "Larger of observed and declared; not added together" if b_both else None)

    h, h_prov, h_refs, h_both = _larger(observed_household_expense_weekly, of("household_expense"))
    add("household", "Household expenses", "minus", -h, h_prov, h_refs,
        "Observed household spending is above the declaration" if h_prov == "observed" and h_both else None)

    inst, lines, i_refs, counted = _instalments(declarations, observed_instalments, weeks_until_new_loan)
    if counted:
        i_prov = "observed" if all(line["provenance"] == "observed" for line, _ in counted) else "declared"
        i_note = "Not declared by the borrower" if any(not has_decl for _, has_decl in counted) else None
    else:
        i_prov, i_note = "inferred", None
        i_refs = [{"kind": "model", "modelId": "affordability", "version": "1", "inputs": [],
                   "assumptions": ["No existing instalments recorded"]}]
    add("instalments", "Existing instalments", "minus", -inst, i_prov, i_refs, i_note)

    base = income + other_weekly + remit
    buffer_note = f"Lender policy: {policy.buffer_pct * 100:g}% of income"
    policy_ref = lambda note: [{"kind": "model", "modelId": "policy", "version": policy.version,
                                "inputs": [], "assumptions": [note]}]
    buffer = round(policy.buffer_pct * base)
    add("buffer", "Safety buffer", "minus", -buffer, "inferred", policy_ref(buffer_note), buffer_note)

    cap = round(policy.cap_pct * base)
    cap_note = f"{policy.cap_pct * 100:g}% of conservative income"
    if policy.cap_abs_paisa is not None:
        cap = min(cap, policy.cap_abs_paisa)
        cap_note += " or the absolute cap, whichever is smaller"

    remaining = base - b - h - inst - buffer
    model_ref = [{"kind": "model", "modelId": "affordability", "version": "1",
                  "inputs": [r for s in steps for r in s["value"]["refs"]],
                  "assumptions": [buffer_note, cap_note]}]
    add("remaining", "Remaining capacity", "subtotal", remaining, "forecast", model_ref)
    add("cap", "Lender policy cap", "cap", cap, "inferred", policy_ref(cap_note), cap_note)
    add("recommended", "Recommended maximum instalment", "result", max(0, min(remaining, cap)), "forecast",
        model_ref, "No capacity left after expenses and buffer" if remaining <= 0 else None)

    return {"status": "ok", "policy_version": policy.version, "steps": steps,
            "recommended_max_instalment": steps[-1]["value"], "instalment_lines": lines}
