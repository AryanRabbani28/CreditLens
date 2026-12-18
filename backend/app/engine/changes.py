"""'What changed' after a new week: before → after lines in English and Bangla, each with its sources."""

from datetime import date

from app.engine.text import bdt, bn, day_month


def _tone(before: int | None, after: int | None, higher_is_better: bool = True) -> str:
    if before is None or after is None or before == after:
        return "info"
    return "positive" if (after > before) == higher_is_better else "warning"


def _money(paisa: int | None) -> dict:
    if paisa is None:
        return {"en": "Insufficient evidence", "bn": "যথেষ্ট প্রমাণ নেই"}
    return {"en": bdt(paisa), "bn": bn(bdt(paisa))}


def what_changed(before: dict, after: dict, week: date, new_rows: list[dict]) -> list[dict]:
    """`before`/`after` are snapshots: newest (date), recommended / capacity (paisa or None), pressure (count, or None
    when no schedule is agreed) and refs per key. `week` is the first instalment week; `new_rows` are the week's refs.
    Each line's `value` is the new figure (paisa for BDT, None without evidence), for the evidence drawer."""

    def upto(d: date) -> dict:
        return {"en": f"to {day_month(d)}", "bn": f"{day_month(d, 'bn')} পর্যন্ত"}

    lines = [
        {"key": "records", "area": {"en": "Statement records", "bn": "স্টেটমেন্টের রেকর্ড"},
         "before": upto(before["newest"]), "after": upto(after["newest"]), "tone": "info", "refs": new_rows,
         "value": len(new_rows), "unit": "count"},
        {"key": "recommended", "area": {"en": "Recommended maximum instalment", "bn": "সুপারিশকৃত সর্বোচ্চ কিস্তি"},
         "before": _money(before["recommended"]), "after": _money(after["recommended"]),
         "tone": _tone(before["recommended"], after["recommended"]), "refs": after["refs"]["recommended"] or new_rows,
         "value": after["recommended"], "unit": "BDT"},
        {"key": "capacity",
         "area": {"en": f"Repayment capacity (P25), week of {day_month(week)}",
                  "bn": f"পরিশোধ-সামর্থ্য (P25), সপ্তাহ শুরু {day_month(week, 'bn')}"},
         "before": _money(before["capacity"]), "after": _money(after["capacity"]),
         "tone": _tone(before["capacity"], after["capacity"]), "refs": [*after["refs"]["capacity"], *new_rows],
         "value": after["capacity"], "unit": "BDT"},
    ]
    if before["pressure"] is not None and after["pressure"] is not None:
        b, a = before["pressure"], after["pressure"]
        lines.append({
            "key": "pressure",
            "area": {"en": "Repayment-pressure weeks on the agreed schedule, next 4 weeks",
                     "bn": "সম্মত কিস্তির সূচিতে চাপের সপ্তাহ, আগামী ৪ সপ্তাহ"},
            "before": {"en": str(b), "bn": bn(str(b))}, "after": {"en": str(a), "bn": bn(str(a))},
            "tone": "critical" if a > b else _tone(b, a, higher_is_better=False),
            "refs": after["refs"]["pressure"] or before["refs"]["pressure"] or after["refs"]["capacity"],
            "value": a, "unit": "weeks",
        })
    return lines
