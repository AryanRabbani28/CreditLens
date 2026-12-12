"""Regenerate the synthetic statement fixtures: python tests/fixtures/make_statements.py (from backend/)."""

import csv
import sys
from dataclasses import replace
from datetime import date, datetime, time, timedelta
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parents[1]))  # backend/, so `app` imports when run as a script

from app.engine.statement_pdf import ground_truth, render_statement, statement_rows
from app.engine.synth import demo_profiles, plan_weeks, to_transactions

START = date(2026, 6, 15)
COLUMNS = ["doc_id", "page", "row", "date", "description", "amount", "direction", "true_category", "duplicate_of"]


def _rows(borrower: str, weeks: int, seed: int):
    profile = next(p for p in demo_profiles() if p.borrower_id == borrower)
    txs = to_transactions(profile, plan_weeks(profile, START, weeks, seed), seed)
    return statement_rows(txs, seed)


def _make(doc_id, rows, name, account, password):
    first, last = rows[0].when.date(), rows[-1].when.date()
    issued = datetime.combine(last + timedelta(days=1), time(16, 5))
    pdf, layout = render_statement(
        rows, name=name, account=account, period=(first, last), issued=issued, password=password
    )
    return pdf, ground_truth(doc_id, rows, layout)


def build() -> dict[str, tuple[bytes, list[dict]]]:
    rina = _rows("rina", 4, 11)
    moriom = _rows("moriom", 16, 12)
    broken = list(rina)
    broken[5] = replace(broken[5], balance_paisa=broken[5].balance_paisa + 1000)
    return {
        "synthetic_statement_rina_4w": _make("synthetic_statement_rina_4w", rina, "RINA SYNTHETIC", "01000000001", "01000000001"),
        "synthetic_statement_moriom_16w": _make("synthetic_statement_moriom_16w", moriom, "MORIOM SYNTHETIC", "01000000002", "01000000002"),
        "synthetic_statement_balance_break": _make("synthetic_statement_balance_break", broken, "RINA SYNTHETIC", "01000000001", None),
    }  # fmt: skip


if __name__ == "__main__":
    for name, (pdf, truth) in build().items():
        (HERE / f"{name}.pdf").write_bytes(pdf)
        with open(HERE / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, COLUMNS, lineterminator="\n")
            w.writeheader()
            w.writerows(truth)
        print(name, len(truth), "rows")
