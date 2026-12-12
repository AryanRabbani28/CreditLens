import io
import logging
import re
from bisect import bisect_right
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

import pdfplumber
from pdfminer.pdfdocument import PDFPasswordIncorrect
from pdfplumber.utils.exceptions import PdfminerException
from PIL import ImageDraw

# pdfminer logs every token it reads (statement text, names, phone numbers) at DEBUG.
logging.getLogger("pdfminer").setLevel(logging.WARNING)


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
PHONE_RE = re.compile(r"(?:880)?01\d{9}")
MAX_PAGES = 50
DPI = 144


def _paisa(text: str) -> int:
    return int(Decimal(text.replace(",", "")) * 100)


def _line_top(words: list[dict], pattern: re.Pattern, last: bool = False) -> float | None:
    """Top of the first (or bottom-most, if last) line of words whose joined text matches pattern."""
    for w in sorted(words, key=lambda x: -x["top"]) if last else words:
        line = [x for x in words if abs(x["top"] - w["top"]) < 1]
        if pattern.search(" ".join(x["text"] for x in line)):
            return min(x["top"] for x in line)
    return None


def _columns(page) -> tuple[list[float], float, float]:
    rects = [r for r in page.rects if r.get("fill") and 10 <= r["height"] <= 20]
    for rect in rects:
        header = sorted((r for r in rects if abs(r["top"] - rect["top"]) < 1), key=lambda r: r["x0"])
        if len(header) == 7:
            return [r["x0"] for r in header] + [header[-1]["x1"]], header[0]["bottom"], header[0]["top"]
    raise ParseError("unrecognised_layout", "Table header not found on a page.", {"page": page.page_number})


def _col(bounds: list[float], x0: float) -> int:
    return max(1, min(bisect_right(bounds, x0 + 1), 7)) - 1  # +1: 1 pt tolerance on the left edge


def _line_keys(words: list[dict]) -> dict[int, float]:
    """id(word) -> top of its line; a new line starts when a word is over 1 pt below the line's first top."""
    key: dict[int, float] = {}
    line_top = None
    for w in sorted(words, key=lambda w: w["top"]):
        if line_top is None or w["top"] - line_top > 1:
            line_top = w["top"]
        key[id(w)] = line_top
    return key


def _group_rows(words: list[dict], bounds: list[float], page: int) -> list[list[dict]]:
    """Split body words into rows, one per date anchor, reading lines top to bottom."""
    key = _line_keys(words)
    groups: list[list[dict]] = []
    for w in sorted(words, key=lambda w: (key[id(w)], w["x0"])):
        if _col(bounds, w["x0"]) == 0 and DATE_RE.match(w["text"]):
            groups.append([])
        if not groups:
            raise ParseError("unreadable_row", "Text found before the first row on a page.", {"page": page, "row_index": 0})
        groups[-1].append(w)
    return groups


def _name_words(words: list[dict], footer_top: float | None) -> list[str]:
    """Footer reads '<label> - <NAME> Page N of M'; the name is what sits between the first '-' and 'Page'."""
    if footer_top is None:
        return []
    line = sorted((w for w in words if 0 <= w["top"] - footer_top < 1), key=lambda w: w["x0"])
    texts = [w["text"] for w in line]
    if "-" not in texts or "Page" not in texts:
        return []
    return texts[texts.index("-") + 1 : texts.index("Page")]


def _pii_boxes(words: list[dict], name: list[str], body: tuple[float, float], notes: list[dict]) -> list[list[float]]:
    """Boxes (PDF points, 1 pt padding) for phone/account numbers, the account holder's name and row notes."""
    hits = [w for w in words if PHONE_RE.search(w["text"])] + notes
    outside = [w for w in words if not body[0] <= w["top"] < body[1]]
    key = _line_keys(outside)
    outside.sort(key=lambda w: (key[id(w)], w["x0"]))
    for i in range(len(outside) - len(name) + 1 if name else 0):  # the whole name in a row outside the table: page-1 header and every footer
        if [w["text"] for w in outside[i : i + len(name)]] == name:
            hits += outside[i : i + len(name)]
    seen = {id(w): w for w in hits}.values()
    return [[round(w["x0"] - 1, 2), round(w["top"] - 1, 2), round(w["x1"] + 1, 2), round(w["bottom"] + 1, 2)] for w in seen]


def _note_words(details: list[dict]) -> list[dict]:
    """Details words after the TRX ID value (all of them if there is no ID), except the '/' separators."""
    texts = [w["text"] for w in details]
    start = texts.index("ID:") + 2 if "ID:" in texts else 0  # no label: fail closed, mask every word
    return [w for w in details[start:] if w["text"] != "/"]


def _page_rows(page) -> tuple[list[dict], list[list[float]], bool]:
    bounds, header_bottom, header_top = _columns(page)
    words = page.extract_words()
    end = _line_top(words, re.compile(r"^End of Statement$"))
    footer_top = _line_top(words, PAGE_RE, last=True)
    body_end = min(t for t in (end, footer_top, page.height) if t is not None)
    groups = _group_rows([w for w in words if header_bottom <= w["top"] < body_end], bounds, page.page_number)

    rows, notes = [], []
    for r, group in enumerate(groups):
        cols: list[list[str]] = [[] for _ in range(7)]
        for w in group:
            cols[_col(bounds, w["x0"])].append(w["text"])
        notes += _note_words([w for w in group if _col(bounds, w["x0"]) == 2])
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
    name = _name_words(words, footer_top)
    boxes = _pii_boxes(words, name, (header_bottom, body_end), notes)
    if not name and page.page_number == 1:  # fail closed: box the left half of everything above the table
        mid = (bounds[0] + bounds[-1]) / 2
        head = [w for w in words if w["top"] < header_top and w["x0"] < mid]
        boxes += _pii_boxes(head, [], (0.0, 0.0), head)
    return rows, boxes, not name


def _page_images(page, boxes: list[list[float]]) -> dict:
    """PNG of the page and a copy with every PII box blacked out, so privacy mode never serves real text."""
    img = page.to_image(resolution=DPI).original.convert("RGB")
    plain = io.BytesIO()
    img.save(plain, "PNG")
    draw, k = ImageDraw.Draw(img), DPI / 72
    for x0, top, x1, bottom in boxes:
        draw.rectangle([x0 * k, top * k, x1 * k, bottom * k], fill=(0, 0, 0))
    masked = io.BytesIO()
    img.save(masked, "PNG")
    return {"png_raw": plain.getvalue(), "png_masked": masked.getvalue()}


def _overview(text: str) -> tuple[tuple[date, date] | None, dict | None]:
    p = re.search(r"Statement Period:\s*(\d+ \w{3} \d{4}) to (\d+ \w{3} \d{4})", text)
    period = tuple(datetime.strptime(g, "%d %b %Y").date() for g in p.groups()) if p else None
    out = re.search(r"Total Out:\s*([\d,]+\.\d\d)", text)
    in_ = re.search(r"Total In:\s*([\d,]+\.\d\d)", text)
    totals = {"in_paisa": _paisa(in_[1]), "out_paisa": _paisa(out[1])} if out and in_ else None
    return period, totals


def parse_pdf(data: bytes, password: str | None = None, render: bool = True) -> dict:
    """Parse a bKash statement PDF. The password is used once to open it.

    Privacy mode must only ever serve `png_masked`; `png_raw` is for the officer's normal view.
    render=False skips page images (pages then carry `pii_boxes` only).
    """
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
        rows, name_missing = [], False
        for p in pdf.pages:
            try:
                page_rows, boxes, missing = _page_rows(p)
            except ParseError:
                raise
            except Exception:  # noqa: BLE001 - never echo statement text
                raise ParseError("unrecognised_layout", "The statement layout was not recognised.", {"page": p.page_number}) from None
            rows += page_rows
            name_missing |= missing and p.page_number == 1
            pages[p.page_number - 1] |= {"pii_boxes": boxes}
            if render:
                try:
                    pages[p.page_number - 1] |= _page_images(p, boxes)
                except Exception:  # noqa: BLE001 - never echo statement text
                    raise ParseError("render_failed", "A statement page could not be rendered.", {"page": p.page_number}) from None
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
    if name_missing:
        warnings.append("pii_name_not_found")
    return {"period": period, "totals": totals, "pages": pages, "rows": rows, "warnings": warnings}
