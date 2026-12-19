"""Reads every boxed amount on the team-written test pages with the trained model and compares it with the labels.

    .venv/Scripts/python train_digits/eval_photos.py ../data/private/ledger-test/labels.json [montage.png]

The photos and labels stay in data/private/ (gitignored); only the counts are reported.
"""

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.digit_model import get_reader
from app.engine.digits import read_amount


def main(labels_path: str, montage: str | None = None):
    labels = json.loads(Path(labels_path).read_text(encoding="utf-8"))
    reader = get_reader()
    rows, crops = [], []
    for page, items in labels["pages"].items():
        img = Image.open(Path(labels_path).parent / page).convert("RGB")
        for box, truth in items:
            crop = img.crop(tuple(box))
            r = read_amount(crop, reader.classify)
            rows.append((page, truth, r["text"], r["confidence"]))
            crops.append((crop, truth, r["text"]))
    exact = sum(t == p for _, t, p, _ in rows)
    digits = sum(len(t) for _, t, _, _ in rows)
    digit_ok = sum(sum(a == b for a, b in zip(t, p)) for _, t, p, _ in rows if len(t) == len(p))
    for page, t, p, c in rows:
        print(f"{page}  {t:>6} -> {p:>6}  conf {c:.2f}  {'ok' if t == p else 'WRONG'}")
    print(f"amounts read exactly: {exact}/{len(rows)}; digits right where the count matched: {digit_ok}/{digits}")
    if montage:
        w, h = 260, 90
        out = Image.new("RGB", (w * 3, (h + 22) * ((len(crops) + 2) // 3)), "white")
        d = ImageDraw.Draw(out)
        for i, (crop, t, p) in enumerate(crops):
            x, y = (i % 3) * w, (i // 3) * (h + 22)
            c = crop.copy()
            c.thumbnail((w - 10, h))
            out.paste(c, (x + 5, y))
            d.text((x + 5, y + h + 4), f"{t} -> {p}", fill="green" if t == p else "red")
        out.save(montage)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
