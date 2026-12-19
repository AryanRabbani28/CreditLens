"""Read a handwritten amount from a box the officer drew on a ledger photo.

Two readers, both pure (the model is passed in, so this module never loads one):
- `read_amount` cuts the box into digits and classifies each one (the digit model).
- `read_whole_amount` reads the whole box at once (the amount model: CNN + BiLSTM trained with CTC), so it
  does not depend on cutting touching or shadowed digits apart.
The training scripts use `digit_input` and `amount_input` too, so an image is prepared the same way when a
model learns and when it reads.
"""

from collections.abc import Callable
from itertools import pairwise

import numpy as np
from PIL import Image, ImageFilter

SIZE = 28  # model input, pixels
INNER = 20  # the digit's longest side inside that square, as in MNIST
MAX_HEIGHT = 160  # bigger crops are shrunk first: the component search walks every pixel
MIN_HEIGHT = 0.45  # a group shorter than this share of the tallest one is a comma, dot or dash
SAME_DIGIT = 0.5  # strokes whose columns overlap this much of the narrower one belong to one digit
LOW_START = 0.45  # a narrow mark that starts below this share of the line's height is a comma, however tall
NARROW = 0.4  # ...narrow meaning under this share of the typical digit's width (a small low ০ stays)
TOUCHING = 1.6  # a group wider than this many times its height is two or more digits written touching
DIGIT_WIDTH = 0.9  # a handwritten digit's usual width, as a share of its height, for counting touching digits

HEIGHT = 40  # amount model input height, pixels; the width follows the box
MAX_WIDTH = 400  # wider boxes are squeezed to this
BLANK = 10  # CTC "no digit here" class, after the ten digits

Classifier = Callable[[np.ndarray], np.ndarray]  # (N, 1, 28, 28) float32 -> (N, 10) probabilities
Recogniser = Callable[[np.ndarray], np.ndarray]  # (1, 1, HEIGHT, W) float32 -> (W // 4, 11) probabilities


def _ink(img: Image.Image) -> np.ndarray:
    """0..1, ink high. Works for dark ink on paper, also in a shadow, and for light strokes on black (the training images).

    Ink is the minority: the middle grey of the crop sits nearer the paper's end of the range than the ink's.
    Dark ink is measured against the paper around it, so a shadow or a fold does not turn grey paper into ink.
    """
    gray = img.convert("L")
    g = np.asarray(gray, dtype=np.float32) / 255
    lo, mid, hi = np.percentile(g, [1, 50, 99])
    if mid - lo < hi - mid:  # light strokes on a dark background
        return g
    # paper estimate: the brightest pixel nearby, found on a quarter-size copy and smoothed back up
    small = gray.resize((max(1, gray.width // 4), max(1, gray.height // 4)))
    k = max(3, (gray.height // 8) | 1)
    paper = small.filter(ImageFilter.MaxFilter(k)).filter(ImageFilter.GaussianBlur(k / 2)).resize(gray.size, Image.Resampling.BILINEAR)
    bg = np.maximum(np.asarray(paper, dtype=np.float32) / 255, g)
    return np.clip(1 - g / np.maximum(bg, 1e-3), 0, 1)


def _otsu(x: np.ndarray) -> float:
    hist, edges = np.histogram(x, bins=64, range=(0, 1))
    w = np.cumsum(hist)
    m = np.cumsum(hist * edges[:-1])
    total, mean = w[-1], m[-1]
    with np.errstate(divide="ignore", invalid="ignore"):
        between = (mean * w - m * total) ** 2 / (w * (total - w))
    return float(edges[np.nanargmax(between) + 1])


def _mask(ink: np.ndarray) -> np.ndarray:
    if ink.max() - ink.min() < 0.25:  # nothing written, just paper texture
        return np.zeros(ink.shape, dtype=bool)
    return ink > max(_otsu(ink), 0.2)


def _components(mask: np.ndarray) -> list[tuple[int, int, int, int]]:
    """Bounding boxes (x0, y0, x1, y1, exclusive ends) of 8-connected ink regions."""
    seen = np.zeros(mask.shape, dtype=bool)
    h, w = mask.shape
    boxes = []
    for y, x in zip(*np.nonzero(mask)):
        if seen[y, x]:
            continue
        seen[y, x] = True
        stack, x0, y0, x1, y1 = [(y, x)], x, y, x, y
        while stack:
            cy, cx = stack.pop()
            x0, y0, x1, y1 = min(x0, cx), min(y0, cy), max(x1, cx), max(y1, cy)
            for ny in (cy - 1, cy, cy + 1):
                for nx in (cx - 1, cx, cx + 1):
                    if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        stack.append((ny, nx))
        boxes.append((int(x0), int(y0), int(x1) + 1, int(y1) + 1))
    return boxes


def _group(boxes: list[tuple[int, int, int, int]]) -> list[tuple[int, int, int, int]]:
    """Merges strokes of one digit, drops commas and dots, returns digits left to right."""
    groups: list[list[int]] = []
    for b in sorted(boxes):
        for g in groups:
            overlap = min(g[2], b[2]) - max(g[0], b[0])
            if overlap > SAME_DIGIT * min(g[2] - g[0], b[2] - b[0]):
                g[:] = [min(g[0], b[0]), min(g[1], b[1]), max(g[2], b[2]), max(g[3], b[3])]
                break
        else:
            groups.append(list(b))
    if not groups:
        return []
    tallest = max(g[3] - g[1] for g in groups)
    digits = [g for g in groups if g[3] - g[1] >= MIN_HEIGHT * tallest]
    top, bottom = min(g[1] for g in digits), max(g[3] for g in digits)
    width = float(np.median([g[2] - g[0] for g in digits]))
    comma = lambda g: g[1] >= top + LOW_START * (bottom - top) and g[2] - g[0] < NARROW * width
    return [tuple(g) for g in sorted(digits) if not comma(g)]


def _split_touching(mask: np.ndarray, box: tuple[int, int, int, int]) -> list[tuple[int, int, int, int]]:
    """Cuts a group of digits written touching at its thinnest columns. A normal-width digit is left alone."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    if w <= TOUCHING * h:
        return [box]
    n = max(2, round(w / (DIGIT_WIDTH * h)))
    ink = mask[y0:y1, x0:x1].sum(axis=0)
    cuts = []
    for k in range(1, n):
        nominal = round(w * k / n)
        lo, hi = max(1, nominal - w // (2 * n)), min(w - 1, nominal + w // (2 * n))
        window = ink[lo:hi]
        cuts.append(lo + int(np.argmin(window + np.abs(np.arange(lo, hi) - nominal) * 1e-3)))
    edges = [0, *cuts, w]
    return [(x0 + a, y0, x0 + b, y1) for a, b in pairwise(edges) if b > a]


def _square(ink: np.ndarray) -> np.ndarray:
    """Scales a cropped digit so its longest side is INNER pixels and centres it on a SIZE square."""
    h, w = ink.shape
    scale = INNER / max(h, w)
    nh, nw = max(1, round(h * scale)), max(1, round(w * scale))
    small = Image.fromarray((ink * 255).astype(np.uint8)).resize((nw, nh), Image.Resampling.LANCZOS)
    out = np.zeros((SIZE, SIZE), dtype=np.float32)
    top, left = (SIZE - nh) // 2, (SIZE - nw) // 2
    out[top : top + nh, left : left + nw] = np.asarray(small, dtype=np.float32) / 255
    peak = out.max()
    return out / peak if peak > 0 else out


def digit_input(img: Image.Image) -> np.ndarray:
    """One isolated digit image -> the model's 28x28 input. Used for training and in tests."""
    ink = _ink(img)
    ys, xs = np.nonzero(_mask(ink))
    if len(ys) == 0:
        return np.zeros((SIZE, SIZE), dtype=np.float32)
    return _square(ink[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1])


def read_amount(img: Image.Image, classify: Classifier) -> dict:
    """Splits the box into digits, reads each one and joins them. Confidence is the weakest digit's."""
    if img.height > MAX_HEIGHT:
        img = img.resize((max(1, round(img.width * MAX_HEIGHT / img.height)), MAX_HEIGHT))
    ink = _ink(img)
    mask = _mask(ink)
    digits = [piece for g in _group(_components(mask)) for piece in _split_touching(mask, g)]
    if not digits:
        return {"text": "", "value": None, "confidence": 0.0, "digits": []}

    batch = np.stack([_square(np.where(mask, ink, 0)[y0:y1, x0:x1]) for x0, y0, x1, y1 in digits])[:, None]
    probs = np.asarray(classify(batch), dtype=np.float32)
    probs = probs / probs.sum(axis=1, keepdims=True)
    h, w = mask.shape
    read = [
        {
            "digit": int(p.argmax()),
            "confidence": round(float(p.max()), 3),
            "box": [round(x0 / w, 3), round(y0 / h, 3), round(x1 / w, 3), round(y1 / h, 3)],
        }
        for p, (x0, y0, x1, y1) in zip(probs, digits)
    ]
    text = "".join(str(d["digit"]) for d in read)
    return {"text": text, "value": int(text), "confidence": min(d["confidence"] for d in read), "digits": read}


def amount_input(img: Image.Image) -> np.ndarray:
    """The whole box -> the amount model's (HEIGHT, W) input: ink high, scaled so the box is HEIGHT tall."""
    if img.height > MAX_HEIGHT:
        img = img.resize((max(1, round(img.width * MAX_HEIGHT / img.height)), MAX_HEIGHT))
    ink = _ink(img)
    width = min(MAX_WIDTH, max(8, round(img.width * HEIGHT / img.height)))
    small = Image.fromarray((ink * 255).astype(np.uint8)).resize((width, HEIGHT), Image.Resampling.LANCZOS)
    x = np.asarray(small, dtype=np.float32) / 255
    # strong strokes reach 1 whatever the pen or light; paper texture alone stays faint
    return np.clip(x / max(float(np.percentile(x, 99.5)), 0.25), 0, 1).astype(np.float32)


def ctc_read(probs: np.ndarray) -> dict:
    """Greedy CTC decoding of (frames, 11) probabilities into the same shape `read_amount` returns.

    A digit's confidence is its best frame. A gap where some digit was nearly as likely as "no digit" counts
    too, so the overall confidence (the weakest of both) also drops when a digit may have been missed.
    """
    best = probs.argmax(axis=1)
    n = len(best)
    read, gaps = [], [1.0]
    t = 0
    while t < n:
        end = t
        while end + 1 < n and best[end + 1] == best[t]:
            end += 1
        if best[t] == BLANK:
            gaps.append(float(probs[t : end + 1, BLANK].min()))
        else:
            read.append({
                "digit": int(best[t]),
                "confidence": round(float(probs[t : end + 1, best[t]].max()), 3),
                "box": [round(t / n, 3), 0.0, round((end + 1) / n, 3), 1.0],
            })
        t = end + 1
    if not read:
        return {"text": "", "value": None, "confidence": 0.0, "digits": []}
    text = "".join(str(d["digit"]) for d in read)
    confidence = round(min(min(d["confidence"] for d in read), min(gaps)), 3)
    return {"text": text, "value": int(text), "confidence": confidence, "digits": read}


def read_whole_amount(img: Image.Image, recognise: Recogniser) -> dict:
    """Reads the whole box with the amount model in one pass."""
    probs = np.asarray(recognise(amount_input(img)[None, None]), dtype=np.float32)
    return ctc_read(probs / probs.sum(axis=1, keepdims=True))
