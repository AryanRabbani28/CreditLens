"""Rule-based transaction categoriser: plain data in, plain data out."""

import re


def _words(*words):
    return re.compile(r"\b(" + "|".join(map(re.escape, words)) + r")\b", re.IGNORECASE)


LENDER = _words("MICROFINANCE", "SAMITY", "NGO", "BRAC", "ASA", "GRAMEEN", "BURO", "TMSS", "SAJIDA", "LOAN", "KISTI")
HOUSEHOLD = _words(
    "PHARMACY", "MEDICAL", "MEDICINE", "GROCERY", "MUDI", "TEXTILE", "TEXTILES", "CLOTH", "CLOTHING",
    "STATIONERY", "SCHOOL", "COLLEGE", "MADRASA", "HOSPITAL", "CLINIC", "DESCO", "DPDC", "NESCO",
    "TITAS", "WASA", "RESTAURANT",
)
BUSINESS = _words(
    "WHOLESALE", "TRADERS", "TRADING", "ENTERPRISE", "ENTERPRISES", "DISTRIBUTOR", "DISTRIBUTORS",
    "SUPPLIER", "SUPPLIERS", "AGRO", "FEED", "HARDWARE", "TRANSPORT",
)
SUPPLY_HINT = _words("STORE", "STORES", "BAZAR", "BAZAAR", "AROT", "AROTDAR", "FISH")


def _r(category, confidence, reason):
    return {"category": category, "confidence": confidence, "reason": reason}


def categorise(description: str, direction: str) -> dict:
    typ, _, details = description.partition(" | ")
    typ = typ.strip().lower()
    out = direction == "out"

    if typ == "cash in":  # unverified type string
        return _r("cash_in", 0.95, "Transaction type is Cash In.")
    if typ == "cash out":  # unverified type string
        return _r("cash_out", 0.95, "Transaction type is Cash Out.")
    if m := LENDER.search(details):
        word = m.group(1).upper()
        if out:
            return _r("loan_repayment", 0.85, f"Paid out to a name containing '{word}', which looks like a lender.")
        return _r("loan_disbursement", 0.85, f"Received from a name containing '{word}', which looks like a lender.")
    if typ == "mobile recharge":
        return _r("household_expense", 0.85, "Transaction type is Mobile Recharge.")
    if typ == "remittance received":
        return _r("transfer_in", 0.9, "Transaction type is Remittance Received.")
    if typ == "government incentive received":
        return _r("transfer_in", 0.8, "Government incentive is an allowance, not a sale.")
    if typ == "bank to bkash" and not out:
        return _r(
            "loan_disbursement", 0.4,
            "Bank to bKash credit may be a loan disbursement or the borrower's own savings; the officer should check.",
        )
    if typ == "mfs transfer (npsb)":
        if out:
            return _r("transfer_out", 0.6, "Transaction type is MFS Transfer (NPSB), sent out.")
        return _r("transfer_in", 0.6, "Transaction type is MFS Transfer (NPSB), received.")
    if typ in ("payment", "bangla qr payment"):
        if not out:
            return _r("business_income", 0.5, f"Incoming {description.partition(' | ')[0]} is treated as a possible sale.")
        if m := HOUSEHOLD.search(details):
            return _r("household_expense", 0.75, f"Merchant name contains '{m.group(1).upper()}', a household keyword.")
        if m := BUSINESS.search(details):
            return _r("business_expense", 0.75, f"Merchant name contains '{m.group(1).upper()}', a business keyword.")
        if m := SUPPLY_HINT.search(details):
            return _r(
                "business_expense", 0.5,
                f"Merchant name contains '{m.group(1).upper()}', which often names a stock supplier; the officer should check.",
            )
        return _r(
            "household_expense", 0.4,
            "Merchant not recognised as a business supplier; the officer should check.",
        )
    if typ == "send money":
        if out:
            return _r(
                "business_expense", 0.4,
                "Sent to a personal number; counted as a possible supplier payment so the outflow is not left out, "
                "but it could be family support, the officer should check.",
            )
        return _r(
            "business_income", 0.6,
            "Received from a personal number; could be a sale or money from family, the officer should check.",
        )
    return _r("other", 0.2, "No rule matched this transaction type.")
