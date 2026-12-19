"""Trains the handwritten Bangla digit reader on BanglaLekha-Isolated (CC BY 4.0) and exports it to ONNX.

Run from backend/ with the training environment (PyTorch is not a backend dependency):
    train_digits/.venv/Scripts/python train_digits/train.py ../data/external/BanglaLekha-Isolated.zip

Writes models/bangla_digits.onnx and models/bangla_digits.json (split, accuracy, settings). Writers are split
into train, validation and test groups, so the test score is on handwriting the model never saw.
"""

import io
import json
import random
import re
import sys
import time
import zipfile
from collections import Counter
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from torch import nn

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.engine.digits import SIZE, digit_input

SEED = 2026
EPOCHS = 12
BATCH = 128
OUT = Path(__file__).resolve().parent.parent / "models"
FIRST_DIGIT_CLASS = 51  # BanglaLekha-Isolated folders 51-60 hold the numerals ০-৯ in order


def load(zip_path: str):
    """(28x28 inputs, labels, writer ids) for the ten numeral classes."""
    xs, ys, writers = [], [], []
    with zipfile.ZipFile(zip_path) as z:
        for name in z.namelist():
            parts = name.split("/")
            if not name.lower().endswith(".png") or len(parts) < 2 or not parts[-2].isdigit():
                continue
            label = int(parts[-2]) - FIRST_DIGIT_CLASS
            if not 0 <= label <= 9:
                continue
            img = Image.open(io.BytesIO(z.read(name)))
            xs.append(digit_input(img))
            ys.append(label)
            # file name: district_institution_gender_age_date_form_class; one form is one writer's ten digits
            f = re.split(r"[_.]", parts[-1])
            writers.append(f"{f[0]}-{f[5]}")
    return np.stack(xs)[:, None], np.array(ys), np.array(writers)


def split_by_writer(writers: np.ndarray, rng: random.Random):
    ids = sorted(set(writers))
    rng.shuffle(ids)
    n = len(ids)
    test, val = set(ids[: n // 10]), set(ids[n // 10 : n // 5])
    return (np.array([w not in test and w not in val for w in writers]),
            np.array([w in val for w in writers]), np.array([w in test for w in writers]))


class Net(nn.Module):
    def __init__(self):
        super().__init__()
        block = lambda i, o: nn.Sequential(
            nn.Conv2d(i, o, 3, padding=1), nn.BatchNorm2d(o), nn.ReLU(),
            nn.Conv2d(o, o, 3, padding=1), nn.BatchNorm2d(o), nn.ReLU(), nn.MaxPool2d(2))
        self.features = nn.Sequential(block(1, 32), block(32, 64), nn.Dropout(0.25))
        self.head = nn.Sequential(nn.Flatten(), nn.Linear(64 * 7 * 7, 128), nn.ReLU(), nn.Dropout(0.4), nn.Linear(128, 10))

    def forward(self, x):
        return self.head(self.features(x))


def augment(x: torch.Tensor) -> torch.Tensor:
    """Small random rotation, scale and shift, plus thicker or thinner strokes, like different pens."""
    n = x.shape[0]
    angle = (torch.rand(n) - 0.5) * 0.35  # about +-10 degrees
    scale = 1 + (torch.rand(n) - 0.5) * 0.25
    shift = (torch.rand(n, 2) - 0.5) * 0.2
    cos, sin = torch.cos(angle) / scale, torch.sin(angle) / scale
    theta = torch.stack([torch.stack([cos, -sin, shift[:, 0]], 1), torch.stack([sin, cos, shift[:, 1]], 1)], 1)
    grid = nn.functional.affine_grid(theta, x.shape, align_corners=False)
    x = nn.functional.grid_sample(x, grid, align_corners=False)
    pen = torch.rand(n)
    thick = nn.functional.max_pool2d(x, 3, 1, 1)
    thin = -nn.functional.max_pool2d(-x, 3, 1, 1)
    x = torch.where((pen < 0.25)[:, None, None, None], thick, x)
    return torch.where((pen > 0.85)[:, None, None, None], thin, x)


def accuracy(model, x, y):
    model.eval()
    with torch.no_grad():
        pred = torch.cat([model(x[i : i + 512]).argmax(1) for i in range(0, len(x), 512)])
    return (pred == y).float().mean().item(), pred


def main(zip_path: str):
    random.seed(SEED)
    np.random.seed(SEED)
    torch.manual_seed(SEED)
    started = time.time()
    x, y, writers = load(zip_path)
    tr, va, te = split_by_writer(writers, random.Random(SEED))
    print(f"{len(y)} digit images from {len(set(writers))} writers; train {tr.sum()}, val {va.sum()}, test {te.sum()}")
    X, Y = torch.from_numpy(x), torch.from_numpy(y)

    model = Net()
    opt = torch.optim.AdamW(model.parameters(), lr=2e-3, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=3e-3, total_steps=EPOCHS * int((tr.sum() + BATCH - 1) // BATCH))
    xtr, ytr = X[tr], Y[tr]
    best, best_state = 0.0, None
    for epoch in range(EPOCHS):
        model.train()
        order = torch.randperm(len(ytr))
        for i in range(0, len(order), BATCH):
            idx = order[i : i + BATCH]
            loss = nn.functional.cross_entropy(model(augment(xtr[idx])), ytr[idx], label_smoothing=0.05)
            opt.zero_grad()
            loss.backward()
            opt.step()
            sched.step()
        val_acc, _ = accuracy(model, X[va], Y[va])
        print(f"epoch {epoch + 1}/{EPOCHS}  loss {loss.item():.3f}  validation accuracy {val_acc:.4f}")
        if val_acc > best:
            best, best_state = val_acc, {k: v.clone() for k, v in model.state_dict().items()}

    model.load_state_dict(best_state)
    test_acc, pred = accuracy(model, X[te], Y[te])
    yt = Y[te].numpy()
    per_digit = {str(d): round(float((pred.numpy()[yt == d] == d).mean()), 4) for d in range(10)}
    confusions = Counter((int(a), int(b)) for a, b in zip(yt, pred.numpy()) if a != b).most_common(5)
    print(f"test accuracy on unseen writers: {test_acc:.4f}")

    OUT.mkdir(exist_ok=True)
    model.eval()
    torch.onnx.export(model, torch.zeros(1, 1, SIZE, SIZE), OUT / "bangla_digits.onnx", input_names=["digits"],
                      output_names=["logits"], dynamic_axes={"digits": {0: "n"}, "logits": {0: "n"}}, dynamo=False)
    (OUT / "bangla_digits.json").write_text(json.dumps({
        "dataset": "BanglaLekha-Isolated v2, numerals only (CC BY 4.0, doi:10.17632/hf6sf8zrkc.2)",
        "images": len(y), "writers": len(set(writers)),
        "split": "by writer, 80/10/10, seed 2026",
        "train": int(tr.sum()), "validation": int(va.sum()), "test": int(te.sum()),
        "validation_accuracy": round(best, 4), "test_accuracy": round(test_acc, 4),
        "test_accuracy_by_digit": per_digit,
        "top_confusions": [{"true": a, "read_as": b, "count": n} for (a, b), n in confusions],
        "epochs": EPOCHS, "seed": SEED, "torch": torch.__version__, "seconds": round(time.time() - started),
    }, indent=2, ensure_ascii=False) + "\n")
    print(f"saved {OUT / 'bangla_digits.onnx'}")


if __name__ == "__main__":
    main(sys.argv[1])
