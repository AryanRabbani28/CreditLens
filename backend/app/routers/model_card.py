import json
from pathlib import Path

from fastapi import APIRouter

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


@router.get("/model-card", response_model=ModelCardOut)
def get_model_card():
    if not RESULTS.exists():
        return {"synthetic": True, "evaluated_at": None, "commit": None, "engine_clean": None, "seeds": None,
                "borrowers": 0, "weeks": 0, "forecast_points": 0, "data_start": None, "data_end": None,
                "models": MODELS, "accuracy": [], "calibration": [], "pressure": []}  # fmt: skip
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
    }  # fmt: skip
