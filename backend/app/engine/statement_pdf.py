"""Synthetic bKash-style statement PDFs for parser tests. Everything here is synthetic and labelled so."""

import io
import random
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from itertools import pairwise

from reportlab.lib.pagesizes import A4
from reportlab.lib.pdfencrypt import StandardEncryption
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen.canvas import Canvas

BANNER = "SYNTHETIC TEST DATA - not a real bKash statement"
CREATOR = "CreditLens synthetic test fixture"
SUPPLIERS = ["BOROKAT STORES", "NOYON TRADERS", "SHOPNO BAZAR", "MITA ENTERPRISE", "PODMA FISH HOUSE"]
SHOPS = ["LAKSHMI GROCERY", "TARA PHARMACY", "ANANDA MUDI DOKAN", "KOROBI TEXTILES", "SUMI STATIONERY"]
NOTES = ["for stock", "baki shodh", "bazar khoroch", "advance", "thanks apa"]
FEE_PAISA = -500

H = A4[1]
COLS = [30, 88, 190, 335, 392, 449, 507, 565]
HEADER_TOP = {1: 232, 2: 72}  # table header rect top on page 1 / later pages
LIMIT = 775
STEP = 8.3


@dataclass(frozen=True)
class StatementRow:
    when: datetime
    type: str
    details: str
    direction: str  # "in" | "out"
    amount_paisa: int
    fee_paisa: int  # <= 0, printed negative
    balance_paisa: int  # running balance after this row, as printed
    category: str


def _phone(rng: random.Random) -> str:
    return f"010{rng.randrange(10**8):08d}"  # unallocated prefix


def statement_rows(transactions: list[dict], seed: int) -> list[StatementRow]:
    rng = random.Random(seed)
    stamped = [
        (datetime.fromisoformat(t["date"]) + timedelta(seconds=rng.randrange(6 * 3600, 23 * 3600)), t)
        for t in transactions
    ]
    stamped.sort(key=lambda s: s[0])  # stable
    used: set[str] = set()

    def trx() -> str:
        while True:
            t = "".join(rng.choices("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789", k=10))
            if t not in used:
                used.add(t)
                return t

    parts = []  # (when, type, details, direction, amount, fee, category)
    for when, t in stamped:
        cat, amount = t["category"], t["amount_paisa"]
        fee = 0
        if cat == "business_income":
            typ, details = "Send Money", f"{_phone(rng)} / TRX ID: {trx()}"
            if rng.random() < 0.1:
                details += f" / {rng.choice(NOTES)}"
        elif cat == "business_expense" and rng.random() < 0.5:
            typ, details, fee = "Send Money", f"{_phone(rng)} / TRX ID: {trx()}", FEE_PAISA
            if rng.random() < 0.1:
                details += f" / {rng.choice(NOTES)}"
        elif cat == "business_expense":
            typ, details = "Payment", f"{rng.choice(SUPPLIERS)} / {_phone(rng)} / TRX ID: {trx()}"
        elif cat == "household_expense" and rng.random() < 0.5:
            typ, details = "Payment", f"{rng.choice(SHOPS)} / {_phone(rng)} / TRX ID: {trx()}"
        elif cat == "household_expense":
            typ, details = "Mobile Recharge", f"{_phone(rng)} / TRX ID: {trx()}"
        elif cat == "loan_repayment":
            typ, details = "Payment", f"SHAPLA SAMITY MICROFINANCE / {_phone(rng)} / TRX ID: {trx()}"
        else:  # loan_disbursement
            typ, details = "Bank to bKash", f"TRX ID: {trx()}"
        parts.append((when, typ, details, t["direction"], amount, fee, cat))

    def delta(p):
        return (p[4] if p[3] == "in" else -p[4]) + p[5]

    low, run = 0, 0
    for p in parts:
        run += delta(p)
        low = min(low, run)
    balance = -low + rng.randint(200, 2000) * 100
    rows = []
    for p in parts:
        balance += delta(p)
        rows.append(StatementRow(*p[:6], balance, p[6]))
    return rows


def _money(paisa: int) -> str:
    return f"{paisa / 100:,.2f}"


def _wrapped(r: StatementRow) -> tuple[list[str], list[str]]:
    return (
        simpleSplit(r.type, "Helvetica", 7, 92) or [""],
        simpleSplit(r.details, "Helvetica", 7, 135) or [""],
    )


def _paginate(rows: list[StatementRow]):
    """Return per-row (page, top, type lines, details lines) and the (page, top) after the last row."""
    placed, page, top = [], 1, HEADER_TOP[1] + 15 + 12.2
    for r in rows:
        tl, dl = _wrapped(r)
        n = max(2, len(tl), len(dl))
        step = 25 + 6 * (n - 2)
        if top + step > LIMIT:
            page, top = page + 1, HEADER_TOP[2] + 15 + 12.2
        placed.append((page, top, tl, dl))
        top += step
    if top + 12 + 33 + 14 > LIMIT:  # end block does not fit
        page, top = page + 1, HEADER_TOP[2] + 15 + 12.2
    return placed, page, top


def render_statement(
    rows: list[StatementRow],
    *,
    name: str,
    account: str,
    period: tuple[date, date],
    issued: datetime,
    password: str | None = None,
) -> tuple[bytes, list[tuple[int, int]]]:
    placed, pages, end_top = _paginate(rows)
    encrypt = StandardEncryption(password, ownerPassword="synthetic-owner", strength=40) if password else None
    buf = io.BytesIO()
    c = Canvas(buf, pagesize=A4, invariant=1, encrypt=encrypt, pageCompression=0)
    c.setCreator(CREATOR)
    c.setProducer(CREATOR)
    c.setAuthor("CreditLens")
    c.setTitle("Synthetic statement")

    def text(x, top, s, size=9, bold=False, align="left"):
        c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
        y = H - top - 0.793 * size
        {"left": c.drawString, "right": c.drawRightString, "center": c.drawCentredString}[align](x, y, s)

    def hline(top):
        c.setLineWidth(0.5)
        c.line(30, H - top, 565, H - top)

    def page_frame(page):
        text(30, 43, BANNER, bold=True)
        hline(805)
        text(30, 815, f"Synthetic statement - {name}", 8)
        text(565, 815, f"Page {page} of {pages}", 8, align="right")
        head = HEADER_TOP[min(page, 2)]
        labels = [
            ("Date & Time", 34, "left"), ("Transaction Type", 93, "left"), ("Transaction Details", 195, "left"),
            ("Out", 387, "right"), ("In", 444, "right"), ("Charge/Fee", 455, "left"), ("Balance", 560, "right"),
        ]  # fmt: skip
        for (x0, x1), (label, x, align) in zip(pairwise(COLS), labels):
            c.setFillGray(0.969)
            c.rect(x0, H - head - 15, x1 - x0, 15, stroke=0, fill=1)
            c.setFillGray(0)
            text(x, head + 3.6, label, bold=True, align=align)

    total_out = sum(r.amount_paisa for r in rows if r.direction == "out") - sum(r.fee_paisa for r in rows)
    total_in = sum(r.amount_paisa for r in rows if r.direction == "in")
    fmt = "%d %b %Y"
    text(297.5, 93, "Statement (synthetic)", 14, True, "center")
    text(30, 124, name, 12, True)
    text(30, 141, f"Account Number: {account}")
    text(370, 121, "User Type: Customer")
    text(370, 133, f"Statement Period: {period[0].strftime(fmt)} to {period[1].strftime(fmt)}")
    text(370, 145, f"Issue Date: {issued.strftime(fmt + ' %I:%M %p')}")
    text(30, 183, "Overview", 12, True)
    text(30, 200, "Total Out:", bold=True)
    text(241, 200, _money(total_out))
    text(30, 212, "Total In:", bold=True)
    text(241, 212, _money(total_in))

    layout, current, index = [], 0, 0
    for r, (page, top, tl, dl) in zip(rows, placed):
        if page != current:
            if current:
                c.showPage()
            current, index = page, 0
            page_frame(page)
        layout.append((page, index))
        index += 1
        text(30, top, r.when.strftime("%d-%b-%y"), 7)
        text(30, top + STEP, r.when.strftime("%I:%M:%S %p"), 7)
        for k, line in enumerate(tl):
            text(93, top + STEP * k, line, 7)
        for k, line in enumerate(dl):
            text(195, top + STEP * k, line, 7)
        amount_x = 387 if r.direction == "out" else 444
        text(amount_x, top, _money(r.amount_paisa), 7, align="right")
        if r.fee_paisa:
            text(499, top, f"-{_money(-r.fee_paisa)}", 7, align="right")
        text(560, top, _money(r.balance_paisa), 7, align="right")

    if current != pages:  # end block moved to a fresh page
        if current:
            c.showPage()
        page_frame(pages)
    base = end_top
    hline(base + 12)
    hline(base + 33)
    text(297.5, base + 18, "End of Statement", 9, True, "center")
    text(30, base + 40, "Synthetic test data generated by CreditLens.", 8)
    c.save()
    return buf.getvalue(), layout


def ground_truth(doc_id: str, rows: list[StatementRow], layout: list[tuple[int, int]]) -> list[dict]:
    return [
        {
            "doc_id": doc_id,
            "page": page,
            "row": row,
            "date": r.when.date().isoformat(),
            "description": f"{r.type} | {r.details}",
            "amount": f"{r.amount_paisa // 100}.{r.amount_paisa % 100:02d}",
            "direction": r.direction,
            "true_category": r.category,
            "duplicate_of": "",
        }
        for r, (page, row) in zip(rows, layout)
    ]
