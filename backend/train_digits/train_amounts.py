"""Trains the whole-amount reader (CNN + BiLSTM + CTC) on synthetic amounts built from real handwritten digits.

Run from backend/ with the training environment (PyTorch is not a backend dependency):
    train_digits/.venv/Scripts/python train_digits/train_amounts.py ../data/external/BanglaLekha-Isolated.zip

Each synthetic amount is 1-6 BanglaLekha digits (CC BY 4.0) by one writer, laid out like a ledger amount: uneven
spacing including touching digits, commas or dots, slant, ruled lines and bits of the rows above and below, then
printed as dark ink on paper with shadows, blur, noise and JPEG. Writers are split exactly as in train.py, so the
validation and test amounts are in handwriting the model never saw. Writes models/bangla_amounts.onnx and .json.
"""

import io
import json
import random
import sys
import time
import zipfile
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFilter
from torch import nn

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.engine.digits import BLANK, HEIGHT, _ink, _mask, amount_input, ctc_read
from train_digits.train import FIRST_DIGIT_CLASS, SEED, split_by_writer

G = 64  # glyph height while composing, pixels
COUNTS = {"train": 120_000, "validation": 4_000, "test": 4_000}
EPOCHS = 10
BATCH = 64
OUT = Path(__file__).resolve().parent.parent / "models"


def load_glyphs(zip_path: str) -> dict[str, dict[int, np.ndarray]]:
    """writer -> digit -> ink crop scaled to G pixels tall (uint8). Cached next to the zip."""
    cache = Path(zip_path).with_name("banglalekha_digit_glyphs.npz")
    if cache.exists():
        z = np.load(cache, allow_pickle=True)
        return z["glyphs"].item()
    glyphs: dict[str, dict[int, np.ndarray]] = {}
    with zipfile.ZipFile(zip_path) as z:
        for name in z.namelist():
            parts = name.split("/")
            if not name.lower().endswith(".png") or len(parts) < 2 or not parts[-2].isdigit():
                continue
            label = int(parts[-2]) - FIRST_DIGIT_CLASS
            if not 0 <= label <= 9:
                continue
            ink = _ink(Image.open(io.BytesIO(z.read(name))))
            ys, xs = np.nonzero(_mask(ink))
            if len(ys) == 0:
                continue
            crop = ink[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1]
            w = max(4, round(crop.shape[1] * G / crop.shape[0]))
            img = Image.fromarray((crop * 255).astype(np.uint8)).resize((min(w, 2 * G), G), Image.Resampling.LANCZOS)
            f = name.split("/")[-1].replace(".", "_").split("_")
            glyphs.setdefault(f"{f[0]}-{f[5]}", {})[label] = np.asarray(img)
    np.savez_compressed(cache, glyphs=np.array(glyphs, dtype=object))
    return glyphs


# --- synthetic amounts -------------------------------------------------------------------------------------------

def _amount(rng: random.Random) -> str:
    n = rng.choices(range(1, 7), weights=[4, 16, 30, 30, 14, 6])[0]
    digits = [str(rng.randint(1, 9))] + [str(rng.randint(0, 9)) for _ in range(n - 1)]
    if n >= 3 and rng.random() < 0.4:  # round amounts are common: 1500, 2000, 12450
        zeros = rng.randint(1, min(3, n - 1))
        digits[n - zeros :] = ["0"] * zeros
    return "".join(digits)


def _comma(rng: random.Random) -> np.ndarray:
    """A comma, a dot or a short tick, as people write between thousands."""
    s = round(G * rng.uniform(0.22, 0.4))
    img = Image.new("L", (s, s), 0)
    d = ImageDraw.Draw(img)
    w = max(2, round(G * rng.uniform(0.05, 0.09)))
    kind = rng.random()
    if kind < 0.5:
        d.line([(s * 0.6, s * 0.1), (s * 0.55, s * 0.5), (s * 0.25, s * 0.95)], fill=255, width=w)
    elif kind < 0.8:
        r = w
        d.ellipse([s / 2 - r, s / 2 - r, s / 2 + r, s / 2 + r], fill=255)
    else:
        d.line([(s * 0.3, s * 0.2), (s * 0.6, s * 0.8)], fill=255, width=w)
    return np.asarray(img)


def _glyph(rng: random.Random, g: np.ndarray) -> np.ndarray:
    img = Image.fromarray(g)
    h = round(G * rng.uniform(0.8, 1.15))
    w = max(4, round(g.shape[1] * h / G * rng.uniform(0.85, 1.15)))
    img = img.resize((w, h), Image.Resampling.BILINEAR).rotate(rng.uniform(-7, 7), Image.Resampling.BILINEAR, expand=True)
    if rng.random() < 0.3:
        img = img.filter(ImageFilter.MaxFilter(3))  # thicker pen
    return np.asarray(img)


def _paste(canvas: np.ndarray, piece: np.ndarray, x: int, y: int) -> None:
    """Max-composites `piece` at (x, y), clipped to the canvas. Overlapping strokes stay strokes."""
    h, w = piece.shape
    H, W = canvas.shape
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 > x0 and y1 > y0:
        canvas[y0:y1, x0:x1] = np.maximum(canvas[y0:y1, x0:x1], piece[y0 - y : y1 - y, x0 - x : x1 - x])


def compose(rng: random.Random, glyphs: dict, writers: list[str]) -> tuple[Image.Image, str]:
    """One synthetic boxed amount as an RGB photo crop, and its digits."""
    text = _amount(rng)
    own = glyphs[rng.choice(writers)]
    n = len(text)
    commas = {0: [], 1: [], 2: [], 3: [0], 4: [1], 5: [0, 2]}[n - 1] if rng.random() < 0.45 else []
    pieces, x = [], 0
    for i, ch in enumerate(text):
        d = int(ch)
        src = own if d in own and rng.random() > 0.1 else glyphs[rng.choice(writers)]
        while d not in src:
            src = glyphs[rng.choice(writers)]
        g = _glyph(rng, src[d])
        if i:
            x += round(G * rng.uniform(-0.18, 0.45))  # negative: touching or overlapping the last digit
        pieces.append((g, x, round((G - g.shape[0]) / 2 + G * rng.uniform(-0.08, 0.08))))
        x += g.shape[1]
        if i in commas:
            c = _comma(rng)
            cx = x + round(G * rng.uniform(0.0, 0.15))
            pieces.append((c, cx, round(G * rng.uniform(0.45, 0.85))))
            x = cx + c.shape[1]
    mt, mb = (round(G * rng.uniform(0.05, 0.5)) for _ in range(2))
    ml, mr = (round(G * rng.uniform(0.05, 0.8)) for _ in range(2))
    canvas = np.zeros((G + mt + mb, x + ml + mr + G // 4), dtype=np.uint8)
    for g, px, py in pieces:
        _paste(canvas, g, px + ml, py + mt)
    H, W = canvas.shape

    # bits of the page that end up inside an officer's box
    if rng.random() < 0.3:  # the rows above or below, cut by the box edge
        other = glyphs[rng.choice(writers)]
        g = _glyph(rng, other[rng.choice(list(other))])
        top = rng.random() < 0.5
        _paste(canvas, g, rng.randint(-g.shape[1] // 2, W), -round(g.shape[0] * rng.uniform(0.6, 0.9)) if top
               else H - round(g.shape[0] * rng.uniform(0.1, 0.4)))
    img = Image.fromarray(canvas)
    d = ImageDraw.Draw(img)
    for _ in range(rng.choices([0, 1, 2], weights=[6, 3, 1])[0]):  # ruled column lines
        lx = rng.choice([rng.randint(0, ml + 4), rng.randint(W - mr - 4, W), rng.randint(0, W)])
        d.line([(lx, 0), (lx + rng.randint(-4, 4), H)], fill=rng.randint(70, 230), width=rng.randint(1, 3))
    if rng.random() < 0.25:  # a ruled row line
        ly = rng.choice([rng.randint(0, mt + 2), rng.randint(H - mb - 2, H)])
        d.line([(0, ly), (W, ly + rng.randint(-3, 3))], fill=rng.randint(70, 200), width=rng.randint(1, 3))
    shear = rng.uniform(-0.3, 0.3)  # slant
    img = img.transform((W + round(abs(shear) * H), H), Image.Transform.AFFINE,
                        (1, shear, -max(0.0, shear) * H, 0, 1, 0), Image.Resampling.BILINEAR)

    # photograph it: phone resolution, paper, light, pen
    th = rng.randint(36, 110)
    tw = max(8, round(img.width * th / img.height))
    ink = np.asarray(img.resize((tw, th), Image.Resampling.BILINEAR), dtype=np.float32) / 255
    if rng.random() < 0.2:
        ink = np.asarray(Image.fromarray((ink * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(3)), np.float32) / 255
    yy, xx = np.mgrid[0:th, 0:tw].astype(np.float32)
    a = rng.uniform(0, 2 * np.pi)
    ramp = (np.cos(a) * xx / tw + np.sin(a) * yy / th)
    paper = rng.uniform(0.55, 0.95) + rng.uniform(-0.15, 0.15) * ramp
    if rng.random() < 0.4:  # a hand or phone shadow with a soft edge
        b = rng.uniform(0, 2 * np.pi)
        side = np.cos(b) * (xx / tw - rng.uniform(0.2, 0.8)) + np.sin(b) * (yy / th - rng.uniform(0.2, 0.8))
        soft = 1 / (1 + np.exp(-side / rng.uniform(0.03, 0.2)))
        paper = paper * (1 - soft * rng.uniform(0.3, 0.65))
    tint = np.array([rng.uniform(0.97, 1.03), 1.0, rng.uniform(0.92, 1.0)], np.float32)
    pen = np.array([0.15, 0.15, 0.45], np.float32) if rng.random() < 0.35 else np.full(3, 0.1, np.float32)
    pen = pen * rng.uniform(0.3, 1.5)
    alpha = (ink * rng.uniform(0.6, 1.0))[..., None]
    rgb = (paper[..., None] * tint) * (1 - alpha) + pen * paper[..., None] * alpha
    rgb += np.random.default_rng(rng.randrange(1 << 30)).normal(0, rng.uniform(0, 0.035), rgb.shape)
    out = Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8))
    if rng.random() < 0.6:
        out = out.filter(ImageFilter.GaussianBlur(rng.uniform(0.2, 1.1)))
    if rng.random() < 0.7:
        buf = io.BytesIO()
        out.save(buf, "JPEG", quality=rng.randint(25, 90))
        out = Image.open(io.BytesIO(buf.getvalue())).convert("RGB")
    return out, text


_G: dict = {}


def _init(glyphs):
    _G["glyphs"] = glyphs


def _make(args):
    seed, writers = args
    rng = random.Random(seed)
    img, text = compose(rng, _G["glyphs"], writers)
    return (amount_input(img) * 255).astype(np.uint8), text


def make_set(pool, writers: list[str], n: int, seed: int):
    return pool.map(_make, [(seed * 10_000_000 + i, writers) for i in range(n)], chunksize=256)


# --- model -------------------------------------------------------------------------------------------------------

class CRNN(nn.Module):
    """(N, 1, 40, W) ink -> (N, W // 4, 11) per-frame logits: ten digits and the CTC blank."""

    def __init__(self):
        super().__init__()
        c = lambda i, o: [nn.Conv2d(i, o, 3, padding=1), nn.BatchNorm2d(o), nn.ReLU()]
        self.features = nn.Sequential(
            *c(1, 32), nn.MaxPool2d(2),  # 20 x W/2
            *c(32, 64), nn.MaxPool2d(2),  # 10 x W/4
            *c(64, 128), *c(128, 128), nn.MaxPool2d((2, 1)),  # 5 x W/4
            nn.Conv2d(128, 160, (5, 1)), nn.BatchNorm2d(160), nn.ReLU(), nn.Dropout(0.2))  # 1 x W/4
        self.rnn = nn.LSTM(160, 128, batch_first=True, bidirectional=True)
        self.head = nn.Linear(256, BLANK + 1)

    def forward(self, x):
        f = self.features(x).squeeze(2).permute(0, 2, 1)
        return self.head(self.rnn(f)[0])


class Probabilities(nn.Module):
    """What the backend runs: one box -> (frames, 11) probabilities."""

    def __init__(self, model):
        super().__init__()
        self.model = model

    def forward(self, x):
        return torch.softmax(self.model(x), dim=-1)[0]


def batches(data, rng: random.Random, shuffle: bool):
    """Batches of similar width, so little padding."""
    order = sorted(range(len(data)), key=lambda i: data[i][0].shape[1] + (rng.random() * 8 if shuffle else 0))
    chunks = [order[i : i + BATCH] for i in range(0, len(order), BATCH)]
    if shuffle:
        rng.shuffle(chunks)
    for idx in chunks:
        width = max(data[i][0].shape[1] for i in idx)
        x = np.zeros((len(idx), 1, HEIGHT, width), np.float32)
        for k, i in enumerate(idx):
            x[k, 0, :, : data[i][0].shape[1]] = data[i][0] / 255
        yield torch.from_numpy(x), [data[i][1] for i in idx], [data[i][0].shape[1] // 4 for i in idx]


def exact(model, data) -> float:
    model.eval()
    right = 0
    with torch.no_grad():
        for x, texts, lengths in batches(data, random.Random(0), False):
            probs = torch.softmax(model(x), -1).numpy()
            right += sum(ctc_read(p[:n])["text"] == t for p, t, n in zip(probs, texts, lengths))
    return right / len(data)


def main(zip_path: str):
    random.seed(SEED)
    torch.manual_seed(SEED)
    started = time.time()
    glyphs = load_glyphs(zip_path)
    ids = np.array(sorted(glyphs))
    tr, va, te = split_by_writer(ids, random.Random(SEED))
    groups = {"train": list(ids[tr]), "validation": list(ids[va]), "test": list(ids[te])}
    print({k: len(v) for k, v in groups.items()}, "writers")
    with Pool(initializer=_init, initargs=(glyphs,)) as pool:
        data = {k: make_set(pool, groups[k], COUNTS[k], seed) for seed, k in enumerate(COUNTS, start=1)}
    print(f"made {sum(len(v) for v in data.values())} synthetic amounts in {time.time() - started:.0f} s")

    model = CRNN()
    steps = EPOCHS * ((len(data["train"]) + BATCH - 1) // BATCH)
    opt = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=2e-3, total_steps=steps)
    ctc = nn.CTCLoss(blank=BLANK, zero_infinity=True)
    rng = random.Random(SEED)
    best, best_state = -1.0, None
    for epoch in range(EPOCHS):
        model.train()
        for x, texts, lengths in batches(data["train"], rng, True):
            logp = nn.functional.log_softmax(model(x), -1).permute(1, 0, 2)
            targets = torch.tensor([int(c) for t in texts for c in t])
            loss = ctc(logp, targets, torch.tensor(lengths), torch.tensor([len(t) for t in texts]))
            opt.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 5)
            opt.step()
            sched.step()
        val = exact(model, data["validation"])
        print(f"epoch {epoch + 1}/{EPOCHS}  loss {loss.item():.3f}  validation exact {val:.4f}  {time.time() - started:.0f} s",
              flush=True)
        if val > best:
            best, best_state = val, {k: v.clone() for k, v in model.state_dict().items()}

    model.load_state_dict(best_state)
    test = exact(model, data["test"])
    print(f"synthetic test amounts read exactly (unseen writers): {test:.4f}")

    OUT.mkdir(exist_ok=True)
    model.eval()
    torch.onnx.export(Probabilities(model), torch.zeros(1, 1, HEIGHT, 160), OUT / "bangla_amounts.onnx",
                      input_names=["box"], output_names=["probs"],
                      dynamic_axes={"box": {3: "width"}, "probs": {0: "frames"}}, dynamo=False)
    (OUT / "bangla_amounts.json").write_text(json.dumps({
        "dataset": "Synthetic amounts made from BanglaLekha-Isolated v2 numerals (CC BY 4.0, doi:10.17632/hf6sf8zrkc.2)",
        "writers": {k: len(v) for k, v in groups.items()},
        "split": "by writer, 80/10/10, seed 2026 (same writers as bangla_digits)",
        "amounts": COUNTS,
        "validation_exact": round(best, 4),
        "test_exact": round(test, 4),
        "test_note": "Synthetic amounts in unseen handwriting, not real ledger photos.",
        "epochs": EPOCHS, "seed": SEED, "torch": torch.__version__, "seconds": round(time.time() - started),
    }, indent=2, ensure_ascii=False) + "\n")
    print(f"saved {OUT / 'bangla_amounts.onnx'}")


if __name__ == "__main__":
    main(sys.argv[1])
