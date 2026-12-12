import io
import re
from bisect import bisect_right
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

import pdfplumber
from pdfminer.pdfdocument import PDFPasswordIncorrect
from pdfplumber.utils.exceptions import PdfminerException


class ParseError(Exception):
    """Messages and details never carry the password or statement text; page/row indexes only."""

    def __init__(self, code: str, message: str, details: dict | None = None):
        super().__init__(f"{code}: {message}")
        self.code, self.message, self.details = code, message, details or {}


def _delta(row: dict) -> int:
    sign = 1 if row["direction"] == "in" else -1
    return sign * row["amount_paisa"] + row["fee_paisa"]


def balance_flags(rows: list[dict]) -> set[int]:
    """Indexes of rows whose printed balance does not follow from the rows before it."""
    # ponytail: row 0 has no opening balance to check against; a misprint there and a jump at
    # row 1 look the same (we flag row 0). Cross-check with the Overview totals in the full parser.
    # The forward scan is O(n^2) in the worst case, fine for statement sizes.
    flags: set[int] = set()
    n = len(rows)
    trusted = rows[0]["balance_paisa"] if rows else 0  # bKash prints no opening balance
    i = 1
    while i < n:
        printed = rows[i]["balance_paisa"]
        exp = trusted + _delta(rows[i])
        if printed == exp:
            trusted = printed
            i += 1
            continue
        k = i + 1
        while k < n:
            exp += _delta(rows[k])
            if rows[k]["balance_paisa"] == exp:
                break
            k += 1
        if k < n:  # chain resumes at k: rows i..k-1 are misprints
            flags.update(range(i, k))
            trusted, i = rows[k]["balance_paisa"], k + 1
        else:  # a real jump (or the last row)
            flags.add(0 if i == 1 else i)
            trusted, i = printed, i + 1
    return flags


DATE_RE = re.compile(r"^\d\d-[A-Z][a-z]{2}-\d\d$")
TIME_RE = re.compile(r"\d\d:\d\d:\d\d [AP]M")
PAGE_RE = re.compile(r"Page \d+ of \d+")
MAX_PAGES = 50


def _paisa(text: str) -> int:
    return int(Decimal(text.replace(",", "")) * 100)


def _line_top(words: list[dict], pattern: re.Pattern, last: bool = False) -> float | None:
    """Top of the first (or bottom-most, if last) line of words whose joined text matches pattern."""
    for w in sorted(words, key=lambda x: -x["top"]) if last else words:
        line = [x for x in words if abs(x["top"] - w["top"]) < 1]
        if pattern.search(" ".join(x["text"] for x in line)):
            return min(x["top"] for x in line)
    return None


def _columns(page) -> tuple[list[float], float]:
    rects = [r for r in page.rects if r.get("fill") and 10 <= r["height"] <= 20]
    for rect in rects:
        header = sorted((r for r in rects if abs(r["top"] - rect["top"]) < 1), key=lambda r: r["x0"])
        if len(header) == 7:
            return [r["x0"] for r in header] + [header[-1]["x1"]], header[0]["bottom"]
    raise ParseError("unrecognised_layout", "Table header not found on a page.", {"page": page.page_number})


def _col(bounds: list[float], x0: float) -> int:
    return max(1, min(bisect_right(bounds, x0 + 1), 7)) - 1  # +1: 1 pt tolerance on the left edge


def _group_rows(words: list[dict], bounds: list[float], page: int) -> list[list[dict]]:
    """Split body words into rows, one per date anchor, reading lines top to bottom."""
    key: dict[int, float] = {}
    line_top = None
    for w in sorted(words, key=lambda w: w["top"]):
        if line_top is None or w["top"] - line_top > 1:
            line_top = w["top"]
        key[id(w)] = line_top
    groups: list[list[dict]] = []
    for w in sorted(words, key=lambda w: (key[id(w)], w["x0"])):
        if _col(bounds, w["x0"]) == 0 and DATE_RE.match(w["text"]):
            groups.append([])
        if not groups:
            raise ParseError("unreadable_row", "Text found before the first row on a page.", {"page": page, "row_index": 0})
        groups[-1].append(w)
    return groups


def _page_rows(page) -> list[dict]:
    bounds, header_bottom = _columns(page)
    words = page.extract_words()
    end = _line_top(words, re.compile(r"^End of Statement$"))
    body_end = min(t for t in (end, _line_top(words, PAGE_RE, last=True), page.height) if t is not None)
    groups = _group_rows([w for w in words if header_bottom <= w["top"] < body_end], bounds, page.page_number)

    rows = []
    for r, group in enumerate(groups):
        cols: list[list[str]] = [[] for _ in range(7)]
        for w in group:
            cols[_col(bounds, w["x0"])].append(w["text"])
        d, type_, details, out, in_, fee, bal = (" ".join(c) for c in cols)
        where = {"page": page.page_number, "row_index": r}
        try:
            if bool(out) == bool(in_):
                raise ValueError
            time_ = datetime.strptime(TIME_RE.search(d).group(), "%I:%M:%S %p").time()
            amount = _paisa(out or in_)
            row = {
                "page": page.page_number,
                "row_index": r,
                "bbox_x0": round(min(w["x0"] for w in group), 2),
                "bbox_top": round(min(w["top"] for w in group), 2),
                "bbox_x1": round(max(w["x1"] for w in group), 2),
                "bbox_bottom": round(max(w["bottom"] for w in group), 2),
                "date": datetime.strptime(group[0]["text"], "%d-%b-%y").date(),
                "time": time_,
                "description": f"{type_} | {details}",
                "amount_paisa": amount,
                "direction": "out" if out else "in",
                "fee_paisa": _paisa(fee) if fee else 0,
                "balance_paisa": _paisa(bal),
                "flags": [],
            }
            if amount <= 0 or row["fee_paisa"] > 0:
                raise ValueError
        except (ValueError, InvalidOperation, AttributeError):
            raise ParseError("unreadable_row", "A statement row could not be read.", where) from None
        rows.append(row)
    return rows


def _overview(text: str) -> tuple[tuple[date, date] | None, dict | None]:
    p = re.search(r"Statement Period:\s*(\d+ \w{3} \d{4}) to (\d+ \w{3} \d{4})", text)
    period = tuple(datetime.strptime(g, "%d %b %Y").date() for g in p.groups()) if p else None
    out = re.search(r"Total Out:\s*([\d,]+\.\d\d)", text)
    in_ = re.search(r"Total In:\s*([\d,]+\.\d\d)", text)
    totals = {"in_paisa": _paisa(in_[1]), "out_paisa": _paisa(out[1])} if out and in_ else None
    return period, totals


def parse_pdf(data: bytes, password: str | None = None) -> dict:
    try:
        pdf = pdfplumber.open(io.BytesIO(data), password=password or None)
    except Exception as e:  # noqa: BLE001 - pdfminer raises many types; all map to a safe ParseError
        cause = e.args[0] if isinstance(e, PdfminerException) and e.args else e
        if isinstance(cause, PDFPasswordIncorrect):
            code = "wrong_password" if password else "password_required"
            raise ParseError(code, "Statement password is missing." if not password else "Statement password is wrong.") from None
        raise ParseError("unreadable_pdf", "The file could not be read as a PDF.") from None
    try:
        try:
            if len(pdf.pages) > MAX_PAGES:
                raise ParseError("too_many_pages", f"Statements over {MAX_PAGES} pages are not supported.", {"pages": len(pdf.pages)})
            pages = [{"page": p.page_number, "width_pt": float(p.width), "height_pt": float(p.height)} for p in pdf.pages]
            period, totals = _overview(pdf.pages[0].extract_text() or "")
        except ParseError:
            raise
        except Exception:  # noqa: BLE001 - never echo statement text
            raise ParseError("unreadable_pdf", "The file could not be read as a PDF.") from None
        rows = []
        for p in pdf.pages:
            try:
                rows += _page_rows(p)
            except ParseError:
                raise
            except Exception:  # noqa: BLE001 - never echo statement text
                raise ParseError("unrecognised_layout", "The statement layout was not recognised.", {"page": p.page_number}) from None
    finally:
        pdf.close()
    if not rows:
        raise ParseError("unrecognised_layout", "No transaction rows found.")

    for i in balance_flags(rows):
        rows[i]["flags"].append("balance_inconsistency")
    got = {
        "in_paisa": sum(r["amount_paisa"] for r in rows if r["direction"] == "in"),
        "out_paisa": sum(r["amount_paisa"] - r["fee_paisa"] for r in rows if r["direction"] == "out"),
    }
    warnings = ["totals_mismatch"] if totals and totals != got else []
    return {"period": period, "totals": totals, "pages": pages, "rows": rows, "warnings": warnings}
