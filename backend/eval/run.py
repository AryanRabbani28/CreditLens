"""Run the pre-registered evaluation seeds once and write eval/results.json, which GET /model-card serves.

Every borrower here is synthetic (app/engine/synth.py). The results are an engine check, never real-world accuracy.

From backend/:
    python -m eval.run --dev    smoke run on two dev seeds; prints the result, writes nothing
    python -m eval.run          the eval seeds, once, at feature freeze (eval/README.md)
"""

import argparse
import json
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date, datetime, timedelta
from functools import reduce
from itertools import repeat
from pathlib import Path
from statistics import mean

from app.db import DHAKA
from app.engine import synth
from app.engine.calendar import monday
from app.engine.forecast import MODEL_ID, MODEL_VERSION, RECENT_WINDOW
from eval.backtest import backtest_rows, bucket, merge, summary, tally

RESULTS = Path(__file__).with_name("results.json")
BACKEND = Path(__file__).parent.parent
PRESSURE_RULES = {"p25": 2, "recent_median": 5}  # backtest row column each rule compares with the week's deductions


def deductions(weeks: list[synth.WeekTruth], origin: int) -> float:
    """Mean weekly business costs + household spending + existing instalment - other income over the RECENT_WINDOW
    weeks before `origin`, paisa: what a week's business income has to cover."""
    seen = weeks[max(0, origin - RECENT_WINDOW) : origin]
    return mean(w.business_cost_paisa + w.household_paisa + w.instalment_paisa - w.other_income_paisa for w in seen)


def score_borrower(weeks: list[synth.WeekTruth]) -> dict:
    """Forecast tally plus pressure-week counts [tp, fn, fp, tn] per rule and horizon bucket.

    A pressure week is one whose actual cash after business costs, household spending and the existing instalment is
    below zero. A rule flags it when its forecast of business income is below the deductions seen before the origin.
    """
    rows = backtest_rows([(w.week_start, w.sales_paisa) for w in weeks])
    pressure = {rule: {} for rule in PRESSURE_RULES}
    seen = {}
    for r in rows:
        h, origin = r[0], r[7]
        if origin not in seen:
            seen[origin] = deductions(weeks, origin)
        actual = weeks[origin + h - 1].surplus_paisa < 0
        for rule, col in PRESSURE_RULES.items():
            flagged = r[col] < seen[origin]
            cell = pressure[rule].setdefault(bucket(h), [0, 0, 0, 0])
            cell[(0 if flagged else 1) if actual else (2 if flagged else 3)] += 1
    return {"borrowers": 1, "weeks": len(weeks), "forecast": tally(rows), "pressure": pressure}


def score(seed: int, n: int, end: date) -> dict:
    """One seed's population, simulated to `end`, pooled."""
    return reduce(merge, (score_borrower(synth.weekly_truth(p, end, seed)) for p in synth.sample_profiles(n, seed)))


def _ratio(num: int, den: int) -> float | None:
    return round(num / den, 3) if den else None  # nothing to measure is not a perfect score


def pressure_summary(pressure: dict) -> dict:
    return {
        rule: {
            b: {"recall": _ratio(tp, tp + fn), "precision": _ratio(tp, tp + fp),
                "pressureWeeks": tp + fn, "flaggedWeeks": tp + fp}
            for b, (tp, fn, fp, _tn) in sorted(cells.items())
        }
        for rule, cells in pressure.items()
    }  # fmt: skip


def _git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], check=False, cwd=BACKEND, capture_output=True, text=True)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dev", action="store_true", help="two dev seeds, 20 borrowers each; print only")
    dev = parser.parse_args(argv).dev
    if not dev and RESULTS.exists():
        sys.exit(f"{RESULTS} exists. The eval seeds run once; see eval/README.md before removing it.")
    today = datetime.now(DHAKA).date()
    end = monday(today)  # simulate up to the last complete week before today
    seeds, n = (list(synth.DEV_SEEDS[:2]), 20) if dev else (list(synth.EVAL_SEEDS), 200)
    with ProcessPoolExecutor() as pool:
        acc = reduce(merge, pool.map(score, seeds, repeat(n), repeat(end)))
    result = {
        "synthetic": True,
        "note": "Synthetic borrowers from app/engine/synth.py: an engine check, not real-world accuracy.",
        "evaluatedAt": today.isoformat(),
        "engineCommit": _git("rev-parse", "--short", "HEAD").stdout.strip(),
        "engineClean": _git("diff", "--quiet", "HEAD", "--", "app/engine").returncode == 0,
        "seeds": [seeds[0], seeds[-1]],
        "borrowersPerSeed": n,
        "dataStart": synth.ORIGIN.isoformat(),
        "dataEnd": (end - timedelta(days=1)).isoformat(),
        "borrowers": acc["borrowers"],
        "weeks": acc["weeks"],
        "model": {"id": MODEL_ID, "version": MODEL_VERSION},
        "forecast": summary(acc["forecast"]),
        "pressure": pressure_summary(acc["pressure"]),
    }
    text = json.dumps(result, indent=2) + "\n"
    if dev:
        print(text)
    else:
        RESULTS.write_text(text, encoding="utf-8")
        print(f"wrote {RESULTS}")


if __name__ == "__main__":
    main()
