"""The only I/O with Gemini. Never log the key, the question, the prompt or the response text."""

import logging
import os
import time

import httpx2

URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
TIMEOUT = 15  # seconds, per model
logger = logging.getLogger("creditlens")


class AiUnavailable(Exception):
    pass


def model_name() -> str:
    return os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")


def fallback_model_name() -> str:
    return os.environ.get("GEMINI_FALLBACK_MODEL", "gemini-2.5-flash")


def _post(model: str, body: dict, key: str) -> dict:
    try:
        r = httpx2.post(URL.format(model=model), json=body, headers={"x-goog-api-key": key}, timeout=TIMEOUT)
    except httpx2.HTTPError as e:
        raise AiUnavailable(type(e).__name__) from None
    if r.status_code != 200:
        logger.warning("Gemini returned HTTP %s", r.status_code)
        raise AiUnavailable(f"HTTP {r.status_code}")
    try:
        data = r.json()
    except ValueError:
        raise AiUnavailable("bad JSON") from None
    if not data.get("candidates"):
        raise AiUnavailable("no candidates")
    return data


def generate(body: dict) -> tuple[dict, int, str]:
    """POST one generateContent request to the main model, then once to the fallback model if that fails.
    Returns (response json, latency ms over every attempt, the model that answered)."""
    key = os.environ.get("GEMINI_API_KEY")  # read per call: tests set and unset it
    if not key:
        raise AiUnavailable("GEMINI_API_KEY is not set")
    started = time.monotonic()
    main, fallback = model_name(), fallback_model_name()
    try:
        model, data = main, _post(main, body, key)
    except AiUnavailable:
        if fallback == main:
            raise
        model, data = fallback, _post(fallback, body, key)
    return data, round((time.monotonic() - started) * 1000), model
