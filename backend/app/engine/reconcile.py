"""Reconciliation: ledger entries against bKash rows. Plain data in, plain data out, integer paisa.

`candidates` lists possible duplicates (same amount, same direction, dates at most 2 days apart), each with a
score, plain-language reasons in English and Bangla, and both sources. Nothing is merged here: `summary` only
subtracts the matches the officer confirmed.
"""

from app.engine.evidence import statement_row_ref

MAX_DAYS = 2
DIRECTION = {"income": "in", "repayment_received": "in", "expense": "out", "credit_given": "out"}
BKASH_WORDS = ("বিকাশ", "bkash")
BN_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")


def _bdt(paisa: int) -> str:
    taka = paisa / 100
    return f"BDT {taka:,.0f}" if paisa % 100 == 0 else f"BDT {taka:,.2f}"


def _bn(s: str) -> str:
    return s.translate(BN_DIGITS)


def ledger_ref(e: dict) -> dict:
    return {"kind": "ledger_entry", "photoId": e["photo_id"], "entryId": e["id"], "marker": e["marker"]}


def candidates(ledger: list[dict], transactions: list[dict], max_days: int = MAX_DAYS) -> list[dict]:
    """Every (entry, row) pair that could be the same money, best first. An entry may have several."""
    out = []
    for e in ledger:
        direction = DIRECTION[e["type"]]
        mentions_bkash = any(w in (e["note"] or "").lower() for w in BKASH_WORDS)
        for t in transactions:
            days = abs((t["date"] - e["date"]).days)
            if t["amount_paisa"] != e["amount_paisa"] or t["direction"] != direction or days > max_days:
                continue
            # ponytail: hand-set weights, not fitted; replace once officers have confirmed/rejected real matches
            score = round(min(1.0, 0.85 - 0.1 * days + (0.15 if mentions_bkash else 0)), 2)
            amount = _bdt(e["amount_paisa"])
            reasons = [
                {"en": f"Same amount ({amount})", "bn": f"একই পরিমাণ ({_bn(amount)})"},
                {"en": "Same date", "bn": "একই তারিখ"} if days == 0 else
                {"en": f"Dates {days} day{'s' if days > 1 else ''} apart", "bn": f"তারিখে {_bn(str(days))} দিনের পার্থক্য"},
                {"en": "Same direction (money in)", "bn": "একই দিক (টাকা এসেছে)"} if direction == "in" else
                {"en": "Same direction (money out)", "bn": "একই দিক (টাকা গেছে)"},
            ]
            if mentions_bkash:
                reasons.append({"en": "Ledger note mentions bKash", "bn": "খাতার নোটে বিকাশ লেখা আছে"})
            out.append({"id": f"{e['id']}:{t['id']}", "ledger_entry_id": e["id"], "transaction_id": t["id"],
                        "score": score, "days_apart": days, "amount_paisa": e["amount_paisa"], "reasons": reasons,
                        "refs": [statement_row_ref(t), ledger_ref(e)]})
    return sorted(out, key=lambda c: (-c["score"], c["days_apart"], c["id"]))


def summary(ledger: list[dict], transactions: list[dict], confirmed: list[dict]) -> dict:
    """Income over the ledger's dates: bKash business income + ledger income − confirmed duplicates.

    A duplicate is subtracted only when its bKash row is inside the period, i.e. was counted in digital income,
    and each row or entry is subtracted at most once.
    """
    if not ledger:
        return {"date_from": None, "date_to": None, "digital_income": 0, "ledger_income": 0,
                "confirmed_duplicates": 0, "reconciled_income": 0,
                "digital_refs": [], "ledger_refs": [], "duplicate_refs": []}
    start, end = min(e["date"] for e in ledger), max(e["date"] for e in ledger)
    digital = [t for t in transactions
               if t["direction"] == "in" and t["category"] == "business_income" and start <= t["date"] <= end]
    # ponytail: repayment_received (customers paying off credit) is left out of income until officers say otherwise
    income = [e for e in ledger if e["type"] == "income"]
    digital_ids, income_ids = {t["id"] for t in digital}, {e["id"] for e in income}
    used_tx, used_entry, dups = set(), set(), []
    for c in confirmed:
        tx_id, entry_id = c["transaction_id"], c["ledger_entry_id"]
        if tx_id in digital_ids and entry_id in income_ids and tx_id not in used_tx and entry_id not in used_entry:
            used_tx.add(tx_id)
            used_entry.add(entry_id)
            dups.append(c)
    d, l, x = (sum(t["amount_paisa"] for t in digital), sum(e["amount_paisa"] for e in income),
               sum(c["amount_paisa"] for c in dups))
    return {"date_from": start, "date_to": end, "digital_income": d, "ledger_income": l,
            "confirmed_duplicates": x, "reconciled_income": d + l - x,
            "digital_refs": [statement_row_ref(t) for t in digital], "ledger_refs": [ledger_ref(e) for e in income],
            "duplicate_refs": [r for c in dups for r in c["refs"]]}
