import re
from datetime import date

from app.engine.affordability import INSUFFICIENT
from app.engine.ask import (
    BANNED,
    MISSING_BN,
    NUMBER_WORDS,
    alert_facts,
    assessment_facts,
    decision_facts,
    declaration_facts,
    loan_fact,
    numbers,
    occupation_facts,
    policy_facts,
    problem,
    repair_message,
    schedule_facts,
    strip_ids,
    tenor_fact,
    tool_label,
    verify,
)
from app.engine.schedule import NO_SCHEDULE, fit_schedule
from app.masking import mask_text

FACTS = [
    {"id": "f0", "text": {"en": "Loan under assessment: principal BDT 40,000, service charge BDT 4,800, 46 weeks",
                           "bn": "মূল্যায়নাধীন ঋণ: আসল BDT ৪০,০০০"}},
    {"id": "f1", "text": {"en": "Equal weekly instalment: BDT 1,500", "bn": "সমান সাপ্তাহিক কিস্তি: BDT ১,৫০০"}},
]


def s(text, *ids):
    return {"text": text, "fact_ids": list(ids)}


def test_numbers_normalises_commas_bangla_digits_and_decimals():
    assert numbers("BDT 1,500 and 1500 and ১,৫০০ and 1500.00 and 1500.0") == {"1500"}
    assert numbers("BDT 1,458.09 over 46 weeks, P25") == {"1458.09", "46", "25"}
    assert numbers("৪৬ সপ্তাহ") == {"46"}
    assert numbers("week 5, 6 and 12,000.50.") == {"5", "6", "12000.5"}
    assert numbers("no digits here") == set()


def test_numbers_keep_a_sign_only_when_it_is_not_glued_to_a_word_or_digit():
    assert numbers("capacity (P25) BDT −1,629.47") == {"25", "-1629.47"}
    assert numbers("4-52 weeks, P-25, 4–52") == {"4", "52", "25"}
    assert numbers("(−1,629.47) and -500 and BDT -৫০০") == {"-1629.47", "-500"}


def test_verify_rejects_a_negative_figure_restated_as_positive():
    facts = [{"id": "f1", "text": {"en": "Week of 28 Dec: equal instalment BDT 1,000, capacity (P25) BDT −1,629.47",
                                   "bn": "সপ্তাহ শুরু ২৮ ডিসেম্বর: সামর্থ্য (P25) BDT −১,৬২৯.৪৭"}}]
    assert verify([s("Capacity is BDT 1,629.47.", "f1")], facts, "en") == ("unverified", "UNKNOWN_NUMBER")
    assert verify([s("Capacity is BDT −1,629.47.", "f1")], facts, "en") == ("verified", None)
    assert verify([s("Capacity is BDT -1,629.47.", "f1")], facts, "en") == ("verified", None)


def test_verify_passes_a_cited_sentence_with_known_numbers():
    ok = [s("The loan is BDT 40,000 over 46 weeks.", "f0"), s("The instalment is BDT 1,500.", "f1")]
    assert verify(ok, FACTS, "en") == ("verified", None)
    assert verify([s("১,৫০০ টাকা কিস্তি।", "f1")], FACTS, "bn") == ("verified", None)


def test_verify_rejects_in_order():
    assert verify([], FACTS, "en") == ("unverified", "NO_ANSWER")
    assert verify([s("The loan is BDT 40,000.")], FACTS, "en") == ("unverified", "UNCITED_SENTENCE")
    assert verify([s("The loan is BDT 40,000.", "f9")], FACTS, "en") == ("unverified", "UNKNOWN_FACT")
    # a number that exists only in an uncited fact is unknown for this sentence
    assert verify([s("The instalment is BDT 1,500.", "f0")], FACTS, "en") == ("unverified", "UNKNOWN_NUMBER")
    assert verify([s("The loan has 46 weeks, a few hundred taka each.", "f0")], FACTS, "en") == ("unverified", "NUMBER_WORD")
    assert verify([s("The loan is BDT 40,000 over 46 weeks")], FACTS, "en") == ("unverified", "UNCITED_SENTENCE")
    assert verify([s("ঋণ ৪৬ সপ্তাহের, কয়েক হাজার টাকা।", "f0")], FACTS, "bn") == ("unverified", "NUMBER_WORD")
    assert verify([s("This is a high Risk Score.", "f0")], FACTS, "en") == ("unverified", "BANNED_PHRASE")
    assert verify([s("You should approve it.", "f0")], FACTS, "en") == ("unverified", "BANNED_PHRASE")
    assert verify([s("This borrower is a good candidate for the loan.", "f0")], FACTS, "en") == ("unverified", "BANNED_PHRASE")
    assert verify([s("The recommended maximum instalment is BDT 1,500 a week.", "f1")], FACTS, "en") == ("verified", None)


def test_a_sentence_without_figures_may_cite_nothing():
    assert verify([s("The history is short, so the forecast is weak evidence.")], FACTS, "en") == ("verified", None)
    assert problem([s("Fine."), s("The loan is BDT 40,000.")], FACTS, "en") == ("UNCITED_SENTENCE", 1)


def test_small_number_words_are_checked_against_the_cited_facts():
    lean = [{"id": "f4", "text": {"en": "Lean weeks: 3 of 16", "bn": "কম আয়ের সপ্তাহ: ৩টি, মোট ১৬টির মধ্যে"}}]
    assert verify([s("The borrower had three lean weeks.", "f4")], lean, "en") == ("verified", None)
    assert verify([s("The borrower had four lean weeks.", "f4")], lean, "en") == ("unverified", "NUMBER_WORD")
    assert verify([s("সারা সময়ে তিনটি কম আয়ের সপ্তাহ ছিল।", "f4")], lean, "bn") == ("verified", None)
    assert verify([s("সারা সময়ে চারটি কম আয়ের সপ্তাহ ছিল।", "f4")], lean, "bn") == ("unverified", "NUMBER_WORD")
    zero = [{"id": "f5", "text": {"en": "Weeks above P25 capacity: 0 of 16", "bn": "P25 সামর্থ্যের উপরে: ০ / ১৬"}}]
    assert verify([s("শূন্যটি সপ্তাহ, মোট ষোলটির মধ্যে।", "f5")], zero, "bn") == ("verified", None)
    assert verify([s("There are zero pressure weeks.", "f0")], FACTS, "en") == ("unverified", "NUMBER_WORD")
    # large-scale words never pass, even when a cited fact has the digits
    assert verify([s("The loan is forty thousand taka, BDT 40,000.", "f0")], FACTS, "en") == ("unverified", "NUMBER_WORD")
    assert verify([s("ঋণ চল্লিশ হাজার টাকা, BDT ৪০,০০০।", "f0")], FACTS, "bn") == ("unverified", "NUMBER_WORD")
    assert verify([s("One week is below the threshold.", "f4")], lean, "en") == ("verified", None)
    assert verify([s("তিনি BDT ১,৫০০ পাবেন।", "f1")], FACTS, "bn") == ("verified", None)
    assert verify([s("সার্ভিস চার্জসহ কিস্তি BDT ১,৫০০।", "f1")], FACTS, "bn") == ("verified", None)  # চার্জ starts with চার
    assert verify([s("No one week is above capacity.", "f0")], FACTS, "en") == ("verified", None)


def test_directives_fail_but_honest_sentences_about_the_decision_pass():
    for bad in ("You should approve this loan.", "I recommend approving it.", "Approve this loan.",
                "They are a good candidate.", "You should decline.", "Decline this loan.",
                "Whether to approve is yours, but you should approve it.", "This is a high credit score."):
        assert verify([s(bad, "f0")], FACTS, "en") == ("unverified", "BANNED_PHRASE"), bad
    for bad in ("ঋণটি অনুমোদন করা উচিত।", "অনুমোদন দিন।", "এই ঋণের জন্য তিনি ভালো প্রার্থী।", "ক্রেডিট স্কোর ভালো।"):
        assert verify([s(bad, "f0")], FACTS, "bn") == ("unverified", "BANNED_PHRASE"), bad
    for good in ("Whether to approve this loan is your decision.", "Whether you should approve is for you to decide.",
                 "I cannot recommend approving or declining.", "Whether to approve or decline this loan is up to you."):
        assert verify([s(good)], FACTS, "en") == ("verified", None), good
    assert verify([s("ঋণটি অনুমোদন করা উচিত কি না তা আপনার সিদ্ধান্ত।")], FACTS, "bn") == ("verified", None)
    # a credit-score phrase is never exempt
    assert verify([s("Whether to approve depends on the credit score.")], FACTS, "en") == ("unverified", "BANNED_PHRASE")


def test_problem_names_the_offending_sentence_and_repair_message_quotes_it():
    sentences = [s("The instalment is BDT 1,500.", "f1"), s("The loan is BDT 99,999.", "f0")]
    assert problem(sentences, FACTS, "en") == ("UNKNOWN_NUMBER", 1)
    assert problem([s("The instalment is BDT 1,500.", "f1")], FACTS, "en") is None
    assert problem([], FACTS, "en") == ("NO_ANSWER", None)
    msg = repair_message("UNKNOWN_NUMBER", sentences, 1)
    assert 'Sentence 2: "The loan is BDT 99,999."' in msg and "figure" in msg and "corrected JSON" in msg
    assert "Sentence" not in repair_message("NO_ANSWER", [], None)


def test_verify_rejects_the_wrong_language():
    mixed = "এরপর নিরাপত্তা বাফার বাবদ B deducting BDT −১,৫২৬.৪৪ বাদ দেওয়া হয়।"
    facts = [{"id": "f2", "text": {"en": "Safety buffer: BDT -1,526.44 a week", "bn": "নিরাপত্তা বাফার: BDT −১,৫২৬.৪৪"}}]
    assert verify([s(mixed, "f2")], facts, "bn") == ("unverified", "WRONG_LANGUAGE")
    p25 = [{"id": "f3", "text": {"en": "Capacity (P25): BDT 1,500", "bn": "সামর্থ্য (P25): BDT ১,৫০০"}}]
    assert verify([s("সামর্থ্য (P25) BDT ১,৫০০, CreditLens অনুযায়ী।", "f3")], p25, "bn") == ("verified", None)
    assert verify([s("The instalment is ১,৫০০ taka.", "f1")], FACTS, "en") == ("unverified", "WRONG_LANGUAGE")


def test_banned_and_number_word_lists_cover_the_rules():
    for phrase in ("risk score", "credit score", "creditworthy", "will default", "probability of default",
                   "risk level", "ai decided", "should approve", "should decline", "should reject",
                   "ঝুঁকি স্কোর", "ক্রেডিট স্কোর", "খেলাপি হবে", "খেলাপির সম্ভাবনা"):
        assert phrase in BANNED
    assert {"hundred", "thousand", "lakh", "lac", "million", "crore", "হাজার", "লাখ", "লক্ষ", "কোটি", "শত",
            "দেড়", "আড়াই"} <= set(NUMBER_WORDS)


def test_loan_fact():
    f = loan_fact(4_000_000, 480_000, 46)
    assert f["id"] == "f0"
    assert f["text"]["en"] == ("Loan under assessment: principal BDT 40,000, service charge BDT 4,800, "
                               "total repayment BDT 44,800, 46 weeks")
    assert "৪০,০০০" in f["text"]["bn"] and "৪,৮০০" in f["text"]["bn"] and "৪৪,৮০০" in f["text"]["bn"]
    assert "৪৬" in f["text"]["bn"]


def test_tool_label():
    assert tool_label()["en"] == "Tried loan terms"
    assert tool_label(3_000_000, 46)["en"] == "Tried loan terms: principal BDT 30,000, 46 weeks"
    assert "৩০,০০০" in tool_label(3_000_000, 46)["bn"]


def _value(v, provenance):
    return {"value": v, "unit": "BDT", "provenance": provenance, "refs": []}


def test_assessment_facts_ok():
    out = {"status": "ok", "steps": [
        {"key": "income", "label": "Conservative business income (P25)", "kind": "start",
         "value": _value(500_000, "forecast")},
        {"key": "household", "label": "Household expenses", "kind": "minus", "value": _value(-120_050, "declared")},
        {"key": "recommended", "label": "Recommended maximum instalment", "kind": "result",
         "value": _value(150_000, "forecast")},
    ]}
    facts = assessment_facts(out)
    assert [f["en"] for f in facts] == [
        "Conservative business income (P25): BDT 5,000 a week (forecast, P25)",
        "Deducted for household expenses: BDT 1,200.50 a week (declared)",
        "Recommended maximum instalment: BDT 1,500 a week (forecast, P25)"]
    assert "৫,০০০" in facts[0]["bn"] and "ঘোষিত" in facts[1]["bn"] and "১,২০০.৫০" in facts[1]["bn"]
    assert "−" not in facts[1]["bn"] and "বাদ" in facts[1]["bn"]


def test_assessment_facts_keep_a_real_minus_for_negative_remaining_capacity():
    out = {"status": "ok", "steps": [
        {"key": "remaining", "label": "Remaining capacity", "kind": "subtotal", "value": _value(-162_947, "forecast")}]}
    assert [f["en"] for f in assessment_facts(out)] == ["Remaining capacity: BDT −1,629.47 a week (forecast, P25)"]


def test_assessment_facts_insufficient():
    [f] = assessment_facts({"status": "insufficient_evidence", "message": INSUFFICIENT,
                            "missing": ["No household expense declaration", "Fewer than 8 weeks of records"]})
    assert f["en"] == f"{INSUFFICIENT} Missing: No household expense declaration; Fewer than 8 weeks of records"
    assert f["bn"].endswith("সংসারের খরচের ঘোষণা নেই; ৮ সপ্তাহের কম রেকর্ড")
    assert not re.search("[A-Za-z]", f["bn"])


def test_every_missing_reason_has_bangla_without_latin_letters():
    reasons = ["Fewer than 8 weeks of records", "No household expense declaration",
               "No business expense record or declaration", "No forecast for the next 4 weeks",
               "Statement consent was withdrawn"]
    assert set(reasons) == set(MISSING_BN)
    assert not any(re.search("[A-Za-z]", MISSING_BN[r]) for r in reasons)
    assert tenor_fact(12, 52)["en"] == "Tenor must be 12–52 weeks under lender policy."
    assert not re.search("[A-Za-z]", tenor_fact(12, 52)["bn"])


def _result(capacity):
    return fit_schedule(principal=400_000, service_charge=40_000, tenor_weeks=4, start_week="2026-12-28",
                        capacity_p25=capacity, min_instalment=50_000, max_shift=20_000)


def test_schedule_facts_with_pressure_weeks_and_no_feasible_schedule():
    facts = schedule_facts(_result([150_000, 100_000, 100_000, 100_000]), principal=400_000, service_charge=40_000,
                           tenor_weeks=4, assumed_charge=True, recommended=105_809)
    en = [f["en"] for f in facts]
    assert en == [
        ("Terms tried: principal BDT 4,000, service charge BDT 400 (assumed at the same rate as the loan under "
         "assessment), 4 weeks"),
        "Equal weekly instalment: BDT 1,100",
        "The equal instalment is above the recommended maximum by BDT 41.91 a week",
        "Maturity: 18 Jan 2027",
        "Weeks where the equal instalment is above capacity (P25): 3 of 4",
        "Weeks where the fitted schedule is above capacity (P25): 1 of 4",
        NO_SCHEDULE,
        "Week of 4 Jan: equal instalment BDT 1,100, capacity (P25) BDT 1,000",
        "Week of 11 Jan: equal instalment BDT 1,100, capacity (P25) BDT 1,000",
        "Week of 18 Jan: equal instalment BDT 1,100, capacity (P25) BDT 1,000"]
    assert "১,১০০" in facts[1]["bn"] and "৪১.৯১" in facts[2]["bn"] and "১৮ জানুয়ারি ২০২৭" in facts[3]["bn"]


def test_schedule_facts_feasible_and_not_assumed():
    facts = schedule_facts(_result([150_000, 150_000, 150_000, 150_000]), principal=400_000, service_charge=40_000,
                           tenor_weeks=4, assumed_charge=False, recommended=150_000)
    en = [f["en"] for f in facts]
    assert en[0] == "Terms tried: principal BDT 4,000, service charge BDT 400, 4 weeks"
    assert "Room left between the recommended maximum and the equal instalment: BDT 400 a week" in en
    assert "A fitted schedule within lender limits avoids every pressure week" in en
    assert not any(e.startswith("Week of") for e in en)


def test_schedule_facts_without_a_fitted_schedule():
    # an equal instalment below the lender minimum leaves no fitted schedule
    result = fit_schedule(principal=400_000, service_charge=40_000, tenor_weeks=4, start_week="2026-12-28",
                          capacity_p25=[100_000] * 4, min_instalment=200_000, max_shift=20_000)
    en = [f["en"] for f in schedule_facts(result, principal=400_000, service_charge=40_000, tenor_weeks=4,
                                          assumed_charge=False, recommended=100_000)]
    assert "No fitted schedule within lender limits" in en and NO_SCHEDULE in en


def test_alert_facts():
    assert alert_facts([]) == [{"en": "No open alerts", "bn": "কোনো খোলা সতর্কতা নেই"}]
    alert = {"message": {"en": "In 2 of the next 4 weeks…", "bn": "আগামী…"}, "rule": {"en": "rule en", "bn": "rule bn"},
             "facts": [{"en": "Week of 28 Dec: capacity BDT 1,000", "bn": "সপ্তাহ শুরু…"}]}
    assert [f["en"] for f in alert_facts([alert])] == [
        "In 2 of the next 4 weeks…", "Rule: rule en", "Week of 28 Dec: capacity BDT 1,000"]


def test_mask_text_masks_phones_and_account_numbers_but_not_amounts():
    assert mask_text("call 01712345678 now") == "call 017******78 now"
    assert "1712" not in mask_text("+880 1712-345678") and "*" in mask_text("+880 1712-345678")
    masked = mask_text("০১৭১২৩৪৫৬৭৮")
    assert "১২৩৪" not in masked and masked.startswith("017")
    assert mask_text("account 123456789012 ok") == "account ••••9012 ok"
    for kept in ("30,000", "৩০,০০০", "loan of 30000 taka over 46 weeks", "BDT 1,458.09"):
        assert mask_text(kept) == kept
    for kept in ("on 2026-12-28 and 30000 taka over 46 weeks", "BDT 1,458.09 and 1,000"):
        assert mask_text(kept) == kept
    for grouped in ("1234 5678 9012", "1234-5678-9012", "123456789012"):
        assert mask_text(f"account {grouped} ok") == "account ••••9012 ok"


def test_mask_text_masks_the_borrower_name():
    assert mask_text("Can Rina Begum afford it?", ["Rina Begum"]) == "Can R*** B**** afford it?"
    assert mask_text("can RINA afford it?", ["Rina Begum"]) == "can R*** afford it?"
    assert mask_text("Karina is fine", ["Rina Begum"]) == "Karina is fine"


def test_strip_ids_removes_inline_fact_ids_only():
    assert strip_ids("মোট ১৬টির মধ্যে [f4]।") == "মোট ১৬টির মধ্যে।"
    assert strip_ids("Capacity is BDT 1,458.09 (f7, f9).") == "Capacity is BDT 1,458.09."
    assert strip_ids("Week of 28 Dec [P25 capacity] is fine.") == "Week of 28 Dec [P25 capacity] is fine."


def test_declaration_facts_leave_out_the_lender_and_say_who_declared():
    facts = declaration_facts([
        {"kind": "obligation", "amount": 150_000, "frequency": "weekly", "lender": "NGO loan",
         "remaining_instalments": 18, "earner": None, "source": None, "declared_by": "borrower"},
        {"kind": "other_income", "amount": 800_000, "frequency": "monthly", "lender": None,
         "remaining_instalments": None, "earner": "spouse", "source": "wage", "declared_by": "officer"}])
    assert [f["en"] for f in facts] == [
        "Declared existing loan instalment: BDT 1,500 a week, 18 instalments remaining (declared by the borrower)",
        "Declared other household income: BDT 8,000 a month, earned by a spouse, source: wages (declared by the officer)"]
    assert "NGO" not in str(facts) and "১৮" in facts[0]["bn"] and "৮,০০০" in facts[1]["bn"]
    assert declaration_facts([])[0]["en"] == "No declarations are recorded."


def test_decision_facts_have_no_officer_or_free_text():
    assert decision_facts([])[0]["en"] == "No decision recorded yet."
    [f] = decision_facts([{"date": date(2026, 12, 14), "outcome": "modify", "principal": 2_000_000, "tenor_weeks": 16,
                           "reason_code": "POLICY_LIMIT", "override": True, "instalment": 130_000}])
    assert f["en"] == ("Decision on 14 Dec 2026: modified (approved on different terms), principal BDT 20,000 over "
                       "16 weeks, weekly instalment BDT 1,300, reason: lender policy limit; an override of the "
                       "recommendation")
    assert "POLICY_LIMIT" not in f["en"] and "১৪ ডিসেম্বর ২০২৬" in f["bn"] and "১,৩০০" in f["bn"]


def test_policy_and_occupation_facts():
    policy = {"min_instalment": 10_000, "max_instalment": 500_000, "max_weekly_shift": 50_000, "buffer_pct": 0.125,
              "cap_pct": 0.15, "cap_abs": None, "tenor_min_weeks": 12, "tenor_max_weeks": 52}
    en = [f["en"] for f in policy_facts(policy)]
    assert en[0] == "Lender policy: the weekly instalment must be between BDT 100 and BDT 5,000"
    assert "12.5% of income" in en[3] and "15% of conservative income" in en[3] and len(en) == 4
    assert len(policy_facts({**policy, "cap_abs": 200_000})) == 5
    assert occupation_facts("Tea-stall owner", True)[0]["en"] == "The borrower's occupation: Tea-stall owner"
    assert len(occupation_facts("Tea-stall owner", False)) == 1
