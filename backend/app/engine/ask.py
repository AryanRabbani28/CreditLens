"""Ask CreditLens: plain data in, plain data out.

Gemini picks engine tools; the engine computes every figure; this module turns engine output into numbered facts
(templates, no LLM) and checks every sentence the LLM writes against those facts. The LLM never computes a number
and never recommends. The loan officer decides.
"""

import re
from datetime import date

from app.engine.affordability import INSUFFICIENT
from app.engine.schedule import NO_SCHEDULE
from app.engine.text import bdt, bn, day_month

SYSTEM_PROMPT = (
    "You help a microfinance loan officer in Bangladesh understand one borrower's figures. You cannot calculate: "
    "call the tools to get facts, and answer only from facts. Write only in the requested language. Copy every "
    "number exactly as it is written in the fact you cite, including any minus sign (Latin digits in English, Bangla digits in Bangla); never "
    "round, convert or combine numbers. Every sentence cites the ids of the facts whose numbers it uses. Explain in "
    "plain words, at most 4 short sentences; for a question about how a figure was worked out, walk from income "
    "through the deductions to the result. Explaining a figure, the pressure weeks or what other loan terms would "
    "do is not a recommendation: answer it. Decline with reason decision only when asked whether to approve or "
    "decline, or how much to lend. Decline with reason out_of_scope only when the question is not about this "
    "borrower's loan, cash flow, schedule or alerts. Never use the phrases \"risk score\", \"credit score\", "
    "\"creditworthy\", \"will default\", \"probability of default\", \"risk level\", \"AI decided\". Fact f0 is the "
    "loan under assessment; for \"this loan\" questions call try_loan_terms with its terms. Cite facts only in "
    "fact_ids, never inside the sentence text."
)

TOOL_DECLARATIONS = [
    {"name": "get_assessment",
     "description": "Affordability breakdown and the recommended maximum weekly instalment for this borrower."},
    {"name": "try_loan_terms",
     "description": "Run the schedule engine and lender limits for loan terms: equal instalment, maturity and the "
                    "weeks where the instalment is above repayment capacity (pressure weeks). Use it for any question "
                    "about this loan's pressure weeks or other loan terms.",
     "parameters": {"type": "object", "required": ["principal_taka", "tenor_weeks"], "properties": {
         "principal_taka": {"type": "number", "description": "Loan principal in taka"},
         "tenor_weeks": {"type": "integer", "description": "Number of weekly instalments"},
         "service_charge_taka": {"type": "number", "description": "Service charge in taka; optional"}}}},
    {"name": "get_alerts", "description": "Open alerts on a loan already agreed in a decision, with the rule that fired."},
]

ANSWER_SCHEMA = {
    "type": "object",
    "required": ["declined", "decline_reason", "sentences"],
    "properties": {
        "declined": {"type": "boolean"},
        "decline_reason": {"type": "string", "enum": ["decision", "out_of_scope", "none"]},
        "sentences": {"type": "array", "items": {
            "type": "object", "required": ["text", "fact_ids"],
            "properties": {"text": {"type": "string"}, "fact_ids": {"type": "array", "items": {"type": "string"}}}}},
    },
}

DECLINE_TEXT = {
    "decision": {"en": "CreditLens does not recommend approving or declining. The officer decides, using the facts below.",
                 "bn": "CreditLens ঋণ অনুমোদন বা প্রত্যাখ্যানের সুপারিশ করে না। কর্মকর্তা নিচের তথ্য দেখে সিদ্ধান্ত নেন।"},
    "out_of_scope": {"en": "CreditLens answers only from this borrower's computed figures: the loan, cash flow, "
                           "schedule and alerts.",
                     "bn": "CreditLens শুধু এই ঋণগ্রহীতার হিসাব করা তথ্য থেকে উত্তর দেয়: ঋণ, নগদ প্রবাহ, কিস্তির সময়সূচি ও সতর্কতা।"},
}

NUMBER_WORDS = ["hundred", "thousand", "lakh", "lac", "million", "crore", "হাজার", "লাখ", "লক্ষ", "কোটি", "শত",
                "দেড়", "আড়াই", "zero", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
                "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen",
                "twenty", "শূন্য", "দুই", "তিন", "চার", "পাঁচ", "ছয়", "সাত", "আট", "দশ", "এগারো", "বারো", "তেরো",
                "চৌদ্দ", "পনেরো", "ষোল", "ষোলো", "সতেরো", "আঠারো", "উনিশ", "বিশ"]
BANNED = ["risk score", "credit score", "creditworthy", "will default", "probability of default", "risk level",
          "ai decided", "ঝুঁকি স্কোর", "ক্রেডিট স্কোর", "খেলাপি হবে", "খেলাপির সম্ভাবনা", "should approve",
          "should decline", "should reject", "recommend approv", "recommend declin", "recommend reject", "approve this",
          "approve the loan", "good candidate", "অনুমোদন করা উচিত", "অনুমোদন দিন", "অনুমোদন করুন"]

STEP_BN = {"income": "রক্ষণশীল ব্যবসায়িক আয় (P25)", "other_income": "পরিবারের অন্যান্য আয়",
           "remittances": "নিয়মিত রেমিট্যান্স", "business": "ব্যবসার খরচ", "household": "সংসারের খরচ",
           "instalments": "চলমান কিস্তি", "buffer": "নিরাপত্তা বাফার", "remaining": "অবশিষ্ট সামর্থ্য",
           "cap": "ঋণদাতার নীতির সীমা", "recommended": "সুপারিশকৃত সর্বোচ্চ কিস্তি"}
PROVENANCE_BN = {"observed": "পর্যবেক্ষিত", "declared": "ঘোষিত", "inferred": "অনুমিত", "forecast": "পূর্বাভাস"}
INSUFFICIENT_BN = "পর্যাপ্ত প্রমাণ নেই, তাই ঋণ পরিশোধের সামর্থ্য অনুমান করা যায়নি।"
NO_SCHEDULE_BN = ("ঋণদাতার সীমার মধ্যে এমন কোনো সময়সূচি নেই যা চাপের সপ্তাহ এড়ায়। "
                  "ঋণের পরিমাণ বা মেয়াদ পুনর্বিবেচনা করুন।")
# the missing-evidence reasons the engine and assessment router produce, in Bangla for the Bangla facts
MISSING_BN = {"Fewer than 8 weeks of records": "৮ সপ্তাহের কম রেকর্ড",
              "No household expense declaration": "সংসারের খরচের ঘোষণা নেই",
              "No business expense record or declaration": "ব্যবসার খরচের রেকর্ড বা ঘোষণা নেই",
              "No forecast for the next 4 weeks": "আগামী ৪ সপ্তাহের পূর্বাভাস নেই",
              "Statement consent was withdrawn": "স্টেটমেন্টের সম্মতি প্রত্যাহার করা হয়েছে"}
PRINCIPAL_BAD = {"en": "Principal must be more than zero.", "bn": "আসল অবশ্যই ০ টাকার বেশি হতে হবে।"}
CHARGE_BAD = {"en": "Service charge cannot be negative.", "bn": "সার্ভিস চার্জ ঋণাত্মক হতে পারে না।"}
TERMS_BAD = {"en": "Those loan terms could not be used.", "bn": "এই ঋণের শর্ত ব্যবহার করা যায়নি।"}


def tenor_fact(min_weeks: int, max_weeks: int) -> dict:
    return {"en": f"Tenor must be {min_weeks}–{max_weeks} weeks under lender policy.",
            "bn": f"মেয়াদ ঋণদাতার নীতি অনুযায়ী {bn(str(min_weeks))}–{bn(str(max_weeks))} সপ্তাহের মধ্যে হতে হবে।"}


def _bdt_bn(paisa: int) -> str:
    return bn(bdt(paisa))


def loan_fact(principal_paisa: int, service_charge_paisa: int, tenor_weeks: int) -> dict:
    return {"id": "f0", "text": {
        "en": f"Loan under assessment: principal {bdt(principal_paisa)}, service charge {bdt(service_charge_paisa)}, "
              f"{tenor_weeks} weeks",
        "bn": f"মূল্যায়নাধীন ঋণ: আসল {_bdt_bn(principal_paisa)}, সার্ভিস চার্জ {_bdt_bn(service_charge_paisa)}, "
              f"{bn(str(tenor_weeks))} সপ্তাহ"}}


def tool_label(name: str, principal_paisa: int | None = None, tenor_weeks: int | None = None) -> dict:
    if name == "get_assessment":
        return {"en": "Checked the assessment", "bn": "মূল্যায়ন দেখা হয়েছে"}
    if name == "get_alerts":
        return {"en": "Checked alerts", "bn": "সতর্কতা দেখা হয়েছে"}
    if principal_paisa is None:  # the tool call carried no usable terms
        return {"en": "Tried loan terms", "bn": "ঋণের শর্ত পরীক্ষা করা হয়েছে"}
    return {"en": f"Tried loan terms: principal {bdt(principal_paisa)}, {tenor_weeks} weeks",
            "bn": f"ঋণের শর্ত পরীক্ষা করা হয়েছে: আসল {_bdt_bn(principal_paisa)}, {bn(str(tenor_weeks))} সপ্তাহ"}


def insufficient_fact(missing: list[str]) -> dict:
    return {"en": f"{INSUFFICIENT} Missing: {'; '.join(missing)}",
            "bn": f"{INSUFFICIENT_BN} অনুপস্থিত: {'; '.join(MISSING_BN.get(m, m) for m in missing)}"}


def assessment_facts(out: dict) -> list[dict]:
    """Affordability engine output (paisa) as one fact per step."""
    if out["status"] != "ok":
        return [insufficient_fact(out["missing"])]
    facts = []
    for step in out["steps"]:
        v = step["value"]
        prov = v["provenance"]
        en = "forecast, P25" if prov == "forecast" else prov
        bn_prov = PROVENANCE_BN[prov] + (", P25" if prov == "forecast" else "")
        facts.append({"en": f"{step['label']}: {bdt(v['value'])} a week ({en})",
                      "bn": f"{STEP_BN[step['key']]}: {_bdt_bn(v['value'])} প্রতি সপ্তাহে ({bn_prov})"})
    return facts


def schedule_facts(result: dict, *, principal: int, service_charge: int, tenor_weeks: int,
                   assumed_charge: bool) -> list[dict]:
    """fit_schedule output (paisa) for the terms tried."""
    rigid, fitted = result["rigid"], result["fitted"]
    assumed = (" (assumed at the same rate as the loan under assessment)",
               " (মূল্যায়নাধীন ঋণের সমান হারে ধরা)") if assumed_charge else ("", "")
    maturity = date.fromisoformat(rigid["totals"]["maturity"])
    facts = [
        {"en": f"Terms tried: principal {bdt(principal)}, service charge {bdt(service_charge)}{assumed[0]}, "
               f"{tenor_weeks} weeks",
         "bn": f"পরীক্ষিত শর্ত: আসল {_bdt_bn(principal)}, সার্ভিস চার্জ {_bdt_bn(service_charge)}{assumed[1]}, "
               f"{bn(str(tenor_weeks))} সপ্তাহ"},
        {"en": f"Equal weekly instalment: {bdt(rigid['weeks'][0]['instalment'])}",
         "bn": f"সমান সাপ্তাহিক কিস্তি: {_bdt_bn(rigid['weeks'][0]['instalment'])}"},
        {"en": f"Maturity: {day_month(maturity, year=True)}",
         "bn": f"মেয়াদ শেষ: {day_month(maturity, 'bn', year=True)}"},
        {"en": f"Weeks where the equal instalment is above capacity (P25): {rigid['pressure_weeks']} of {tenor_weeks}",
         "bn": f"সমান কিস্তি সামর্থ্যের (P25) চেয়ে বেশি এমন সপ্তাহ: {bn(str(rigid['pressure_weeks']))}টি, "
               f"মোট {bn(str(tenor_weeks))}টির মধ্যে"},
    ]
    if fitted:
        facts.append({"en": f"Weeks where the fitted schedule is above capacity (P25): {fitted['pressure_weeks']} "
                            f"of {tenor_weeks}",
                      "bn": f"সমন্বিত সময়সূচিতে সামর্থ্যের (P25) চেয়ে বেশি এমন সপ্তাহ: "
                            f"{bn(str(fitted['pressure_weeks']))}টি, মোট {bn(str(tenor_weeks))}টির মধ্যে"})
    else:
        facts.append({"en": "No fitted schedule within lender limits",
                      "bn": "ঋণদাতার সীমার মধ্যে কোনো সমন্বিত সময়সূচি নেই"})
    facts.append({"en": "A fitted schedule within lender limits avoids every pressure week",
                  "bn": "ঋণদাতার সীমার মধ্যে একটি সমন্বিত সময়সূচি সব চাপের সপ্তাহ এড়ায়"}
                 if result["feasible"] else {"en": NO_SCHEDULE, "bn": NO_SCHEDULE_BN})
    for w in [w for w in rigid["weeks"] if w["pressure"]][:4]:
        d = date.fromisoformat(w["week_start"])
        facts.append({"en": f"Week of {day_month(d)}: equal instalment {bdt(w['instalment'])}, capacity (P25) "
                            f"{bdt(w['capacity_p25'])}",
                      "bn": f"সপ্তাহ শুরু {day_month(d, 'bn')}: সমান কিস্তি {_bdt_bn(w['instalment'])}, "
                            f"সামর্থ্য (P25) {_bdt_bn(w['capacity_p25'])}"})
    return facts


def alert_facts(alerts: list[dict]) -> list[dict]:
    """Engine alerts (they already carry en/bn): the message, the rule that fired, then the computed facts."""
    if not alerts:
        return [{"en": "No open alerts", "bn": "কোনো খোলা সতর্কতা নেই"}]
    facts = []
    for a in alerts:
        facts += [a["message"], {"en": f"Rule: {a['rule']['en']}", "bn": f"নিয়ম: {a['rule']['bn']}"}, *a["facts"]]
    return facts


_NUMBER = re.compile(r"(?:(?<!\w)[−-])?\d+(?:,\d{3})*(?:\.\d+)?")  # a minus counts as a sign unless glued to a word or digit ("4-52", "P-25")


_INLINE_IDS = re.compile(r"\s*[\[(]\s*f\d+(?:\s*[,;]\s*f\d+)*\s*[\])]")


def strip_ids(text: str) -> str:
    """Drop fact ids the model wrote into the sentence ("… 16 weeks [f4]."): they belong in fact_ids."""
    return _INLINE_IDS.sub("", text).strip()


def numbers(text: str) -> set[str]:
    """Every number in the text as a canonical string: Latin digits, no thousands commas, no trailing decimal zeros,
    a leading "-" for a negative (written - or −)."""
    out = set()
    for m in _NUMBER.findall("".join(str(int(c)) if c.isdecimal() else c for c in text)):
        n = m.replace(",", "").replace("−", "-")
        out.add(n.rstrip("0").rstrip(".") if "." in n else n)
    return out


def _has_number_word(low: str) -> bool:
    return any(re.search(rf"\b{w}s?\b", low) if w.isascii()
               else re.search(rf"(?<![\u0980-\u09ff]){w}(?![\u0981-\u0983\u09bc-\u09cd\u09d7])", low) for w in NUMBER_WORDS)


_LATIN_OK = {"BDT", "CreditLens", "Gemini", "Tk"}  # Latin words allowed inside a Bangla answer (P25 is stripped first)


def _wrong_language(text: str, lang: str) -> bool:
    if lang == "en":
        return re.search("[\u0980-\u09ff]", text) is not None
    return any(w not in _LATIN_OK for w in re.findall("[A-Za-z]+", re.sub(r"P\d+", "", text)))


def verify(sentences: list[dict], facts: list[dict], lang: str) -> tuple[str, str | None]:
    """("verified", None) or ("unverified", REASON). sentences: [{text, fact_ids}]; facts: [{id, text: {en, bn}}].
    lang ("en" | "bn") is the answer language: Bangla script in English, or Latin words (except BDT, P25, CreditLens,
    Gemini, Tk) in Bangla, is WRONG_LANGUAGE.

    # ponytail: a digit check, not a semantic one. A sentence can still misread a fact it cites correctly; the UI
    # shows the facts beside it. Upgrade path: template-fill the sentences from fact ids.
    """
    if not sentences:
        return "unverified", "NO_ANSWER"
    known = {f["id"]: numbers(f["text"]["en"]) | numbers(f["text"]["bn"]) for f in facts}
    for s in sentences:
        ids = s["fact_ids"]
        if not ids:
            return "unverified", "UNCITED_SENTENCE"
        if any(i not in known for i in ids):
            return "unverified", "UNKNOWN_FACT"
        if not numbers(s["text"]) <= set().union(*(known[i] for i in ids)):
            return "unverified", "UNKNOWN_NUMBER"
        low = s["text"].lower()
        if _has_number_word(low):
            return "unverified", "NUMBER_WORD"
        if any(p in low for p in BANNED):
            return "unverified", "BANNED_PHRASE"
        if _wrong_language(s["text"], lang):
            return "unverified", "WRONG_LANGUAGE"
    return "verified", None
