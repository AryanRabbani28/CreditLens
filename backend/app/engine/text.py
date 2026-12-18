"""The one place engine text formats money and dates, in English and Bangla. Templates only: no LLM."""

from datetime import date

BN_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")
MONTHS_EN = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MONTHS_BN = ["জানুয়ারি", "ফেব্রুয়ারি", "মার্চ", "এপ্রিল", "মে", "জুন", "জুলাই", "আগস্ট", "সেপ্টেম্বর", "অক্টোবর", "নভেম্বর",
             "ডিসেম্বর"]


def bdt(paisa: int) -> str:
    """BDT 1,500 or BDT 1,458.09; a true minus sign for negatives."""
    taka = abs(paisa) / 100
    body = f"{taka:,.0f}" if paisa % 100 == 0 else f"{taka:,.2f}"
    return f"BDT {'−' if paisa < 0 else ''}{body}"


def bn(s: str) -> str:
    """Bangla digits for a string built from the English template."""
    return s.translate(BN_DIGITS)


def day_month(d: date, lang: str = "en", year: bool = False) -> str:
    if lang == "bn":
        return bn(f"{d.day} {MONTHS_BN[d.month - 1]}" + (f" {d.year}" if year else ""))
    return f"{d.day} {MONTHS_EN[d.month - 1]}" + (f" {d.year}" if year else "")
