"""Loads the trained Bangla reader models once and runs them. The only module that imports onnxruntime.

bangla_digits (one digit at a time) is required. bangla_amounts (the whole box at once) is optional: without it
the reader cuts the box into digits as before.
"""

import json
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import numpy as np

from app.engine.digits import Classifier, Recogniser
from app.errors import ApiError

MODELS = Path(__file__).resolve().parent.parent / "models"
NAME = "bangla_digits"
AMOUNTS = "bangla_amounts"


@dataclass(frozen=True)
class Reader:
    classify: Classifier
    info: dict  # bangla_digits.json: dataset, split and test accuracy
    recognise: Recogniser | None = None  # the whole-amount model, when it is installed
    amount_info: dict | None = None  # bangla_amounts.json


def _session(onnx: Path):
    import onnxruntime as ort

    session = ort.InferenceSession(str(onnx), providers=["CPUExecutionProvider"])
    return session, session.get_inputs()[0].name


@cache
def _load() -> Reader | None:
    onnx, meta = MODELS / f"{NAME}.onnx", MODELS / f"{NAME}.json"
    if not onnx.exists() or not meta.exists():
        return None
    session, feed = _session(onnx)

    def classify(batch: np.ndarray) -> np.ndarray:
        logits = session.run(None, {feed: batch.astype(np.float32)})[0]
        e = np.exp(logits - logits.max(axis=1, keepdims=True))
        return e / e.sum(axis=1, keepdims=True)

    info = {"name": NAME, **json.loads(meta.read_text(encoding="utf-8"))}
    a_onnx, a_meta = MODELS / f"{AMOUNTS}.onnx", MODELS / f"{AMOUNTS}.json"
    if not a_onnx.exists() or not a_meta.exists():
        return Reader(classify, info)
    a_session, a_feed = _session(a_onnx)

    def recognise(box: np.ndarray) -> np.ndarray:
        return a_session.run(None, {a_feed: box.astype(np.float32)})[0]

    return Reader(classify, info, recognise, {"name": AMOUNTS, **json.loads(a_meta.read_text(encoding="utf-8"))})


def get_reader() -> Reader:
    """FastAPI dependency. Tests override it with a fake classifier."""
    reader = _load()
    if reader is None:
        raise ApiError(503, "MODEL_UNAVAILABLE", "The ledger amount reader is not available on this server.")
    return reader
