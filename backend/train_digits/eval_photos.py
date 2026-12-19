"""Reads every boxed amount on the team-written test pages and compares it with the labels.

Columns: the digit reader (cuts the box into digits), the whole-amount reader (if models/bangla_amounts.onnx exists)
and "best": whichever of the two is more confident. Confidence is checked too: are the confident reads right?

    .venv/Scripts/python train_digits/eval_photos.py ../data/private/ledger-test/labels.json [montage.png]

The photos and labels stay in data/private/ (gitignored). Only counts are reported, and saved to
models/halkhata_real_test.json for the model card.
"""

import datetime
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.digit_model import MODELS, get_reader
from app.engine.digits import read_amount, read_whole_amount


def main(labels_path: str, montage: str | None = None):
    labels = json.loads(Path(labels_path).read_text(encoding="utf-8"))
    reader = get_reader()
    readers = {"digits": lambda c: read_amount(c, reader.classify)}
    if reader.recognise:
        readers["whole"] = lambda c: read_whole_amount(c, reader.recognise)
    rows, crops = [], []
    for page, items in labels["pages"].items():
        img = Image.open(Path(labels_path).parent / page).convert("RGB")
        for box, truth in items:
            crop = img.crop(tuple(box))
            reads = {k: f(crop) for k, f in readers.items()}
            reads["best"] = max(reads.values(), key=lambda r: r["confidence"])
            rows.append((page, truth, reads))
            crops.append((crop, truth, reads["best"]["text"]))
    for page, t, reads in rows:
        cells = "  ".join(f"{k} {r['text']:>6} {r['confidence']:.2f} {'ok' if r['text'] == t else '--'}" for k, r in reads.items())
        print(f"{page}  {t:>6}  {cells}")
    names = {"digits": reader.info["name"], "whole": (reader.amount_info or {}).get("name")}
    saved = []
    for k in rows[0][2]:
        got = [(r[k]["text"] == t, r[k]["confidence"]) for _, t, r in rows]
        sure = [ok for ok, c in got if c >= 0.75]
        print(f"{k:>6}: amounts read exactly {sum(ok for ok, _ in got)}/{len(got)}; "
              f"confidence >= 0.75: {sum(sure)}/{len(sure)} right, below: {sum(ok for ok, c in got if c < 0.75)}/{len(got) - len(sure)}")
        if k in names:
            saved.append({"model": names[k], "exact": sum(ok for ok, _ in got),
                          "confident": len(sure), "confident_right": sum(sure)})
    (MODELS / "halkhata_real_test.json").write_text(json.dumps({
        "evaluated_at": datetime.date.today().isoformat(),
        "pages": len(labels["pages"]), "amounts": len(rows),
        "readers": saved,
    }, indent=2) + "\n", encoding="utf-8")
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
