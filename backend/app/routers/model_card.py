import json
from pathlib import Path

from fastapi import APIRouter

from app.digit_model import MODELS as READER_MODELS
from app.engine.forecast import MODEL_VERSION
from app.schemas import ModelCardOut

router = APIRouter(tags=["model-card"])

RESULTS = Path(__file__).parents[2] / "eval" / "results.json"  # written once by `python -m eval.run`
TARGET_ABOVE = {"p25": 0.75, "p50": 0.5, "p75": 0.25}
MODELS = [
    {"id": "recent_median", "kind": "baseline"},
    {"id": "seasonal_naive_event", "kind": "baseline"},
    {"id": "residual_quantile_p50", "kind": "quantile", "version": MODEL_VERSION},
]


READERS = [("bangla_amounts", "amount", "test_exact"), ("bangla_digits", "digit", "test_accuracy")]  # preferred first


def _ledger_reader() -> dict | None:
    """Dataset scores from each installed model's .json, plus the team-written photo test if it was run."""
    found = [(name, unit, json.loads((READER_MODELS / f"{name}.json").read_text(encoding="utf-8"))[key])
             for name, unit, key in READERS if (READER_MODELS / f"{name}.json").exists()]
    if not found:
        return None
    path = READER_MODELS / "halkhata_real_test.json"
    real = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"readers": []}
    by_model = {r["model"]: r for r in real["readers"]}
    return {
        "evaluated_at": real.get("evaluated_at"), "pages": real.get("pages", 0), "amounts": real.get("amounts", 0),
        "readers": [{"model": name, "in_use": i == 0, "test_unit": unit, "test": test,
                     "real_exact": by_model.get(name, {}).get("exact"),
                     "real_confident": by_model.get(name, {}).get("confident"),
                     "real_confident_right": by_model.get(name, {}).get("confident_right")}
                    for i, (name, unit, test) in enumerate(found)],
    }  # fmt: skip


@router.get("/model-card", response_model=ModelCardOut)
def get_model_card():
    if not RESULTS.exists():
        return {"synthetic": True, "evaluated_at": None, "commit": None, "engine_clean": None, "seeds": None,
                "borrowers": 0, "weeks": 0, "forecast_points": 0, "data_start": None, "data_end": None,
                "models": MODELS, "accuracy": [], "calibration": [], "pressure": [],
                "ledger_reader": _ledger_reader()}  # fmt: skip
    r = json.loads(RESULTS.read_text(encoding="utf-8"))
    f = r["forecast"]
    return {
        "synthetic": r["synthetic"],
        "evaluated_at": r["evaluatedAt"],
        "commit": r["engineCommit"],
        "engine_clean": r["engineClean"],
        "seeds": r["seeds"],
        "borrowers": r["borrowers"],
        "weeks": r["weeks"],
        "forecast_points": f["n"],
        "data_start": r["dataStart"],
        "data_end": r["dataEnd"],
        "models": [m | {"version": r["model"]["version"]} if m["kind"] == "quantile" else m for m in MODELS],
        "accuracy": [{"model_id": m, "horizon": h, "metric": "mae_bdt", "value": v}
                     for m, cells in f["mae"].items() for h, v in cells.items()],
        # coverage counts actuals at or below the quantile; the card shows the share above it
        "calibration": [{"quantile": q, "target": TARGET_ABOVE[q], "observed": round(1 - c, 3)}
                        for q, c in f["coverage"].items()],
        "pressure": [{"rule": rule, "horizon": h, "recall": c["recall"], "precision": c["precision"],
                      "pressure_weeks": c["pressureWeeks"], "flagged_weeks": c["flaggedWeeks"]}
                     for rule, cells in r["pressure"].items() for h, c in cells.items()],
        "ledger_reader": _ledger_reader(),
    }  # fmt: skip
