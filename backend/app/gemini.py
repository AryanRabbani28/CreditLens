"""The only I/O with Gemini. Never log the key, the question, the prompt or the response text."""

import logging
import os
import time

import httpx2

URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
logger = logging.getLogger("creditlens")


class AiUnavailable(Exception):
    pass


def model_name() -> str:
    return os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")


def generate(body: dict) -> tuple[dict, int]:
    """POST one generateContent request. Returns (response json, latency ms)."""
    key = os.environ.get("GEMINI_API_KEY")  # read per call: tests set and unset it
    if not key:
        raise AiUnavailable("GEMINI_API_KEY is not set")
    started = time.monotonic()
    try:
        r = httpx2.post(URL.format(model=model_name()), json=body, headers={"x-goog-api-key": key}, timeout=30)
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
    return data, round((time.monotonic() - started) * 1000)
