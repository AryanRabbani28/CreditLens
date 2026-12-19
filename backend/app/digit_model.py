"""Loads the trained Bangla digit model once and runs it. The only module that imports onnxruntime."""

import json
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import numpy as np

from app.engine.digits import Classifier
from app.errors import ApiError

MODELS = Path(__file__).resolve().parent.parent / "models"
NAME = "bangla_digits"


@dataclass(frozen=True)
class Reader:
    classify: Classifier
    info: dict  # bangla_digits.json: dataset, split and test accuracy


@cache
def _load() -> Reader | None:
    onnx, meta = MODELS / f"{NAME}.onnx", MODELS / f"{NAME}.json"
    if not onnx.exists() or not meta.exists():
        return None
    import onnxruntime as ort

    session = ort.InferenceSession(str(onnx), providers=["CPUExecutionProvider"])
    feed = session.get_inputs()[0].name

    def classify(batch: np.ndarray) -> np.ndarray:
        logits = session.run(None, {feed: batch.astype(np.float32)})[0]
        e = np.exp(logits - logits.max(axis=1, keepdims=True))
        return e / e.sum(axis=1, keepdims=True)

    return Reader(classify, {"name": NAME, **json.loads(meta.read_text(encoding="utf-8"))})


def get_reader() -> Reader:
    """FastAPI dependency. Tests override it with a fake classifier."""
    reader = _load()
    if reader is None:
        raise ApiError(503, "MODEL_UNAVAILABLE", "The ledger digit reader is not available on this server.")
    return reader
