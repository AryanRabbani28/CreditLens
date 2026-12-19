import numpy as np
from PIL import Image, ImageDraw

from app.engine.digits import (
    BLANK,
    HEIGHT,
    amount_input,
    ctc_read,
    digit_input,
    read_amount,
    read_whole_amount,
)


def page(blobs, size=(240, 80), ink=0, paper=255):
    """A white crop with dark rectangles standing in for handwritten strokes."""
    img = Image.new("L", size, paper)
    d = ImageDraw.Draw(img)
    for box in blobs:
        d.rectangle(box, fill=ink)
    return img


def fake_classifier(answers):
    """Returns one-hot probabilities for the answers in left-to-right order, so tests see the order used."""
    calls = []

    def classify(batch):
        calls.append(batch.shape)
        out = np.full((len(batch), 10), 0.01, dtype=np.float32)
        for i, (digit, p) in enumerate(answers[: len(batch)]):
            out[i, digit] = p
        return out

    classify.calls = calls
    return classify


def test_reads_digits_left_to_right_and_joins_them():
    img = page([(20, 15, 45, 65), (70, 15, 95, 65), (120, 15, 145, 65)])
    out = read_amount(img, fake_classifier([(6, 0.97), (3, 0.9), (5, 0.8)]))
    assert out["text"] == "635"
    assert out["value"] == 635
    assert [d["digit"] for d in out["digits"]] == [6, 3, 5]


def test_confidence_is_the_weakest_digit():
    img = page([(20, 15, 45, 65), (70, 15, 95, 65)])
    out = read_amount(img, fake_classifier([(1, 0.99), (2, 0.6)]))
    assert out["confidence"] == round(0.6 / (0.6 + 9 * 0.01), 3)


def test_ignores_commas_and_dots_between_digits():
    comma = (100, 55, 104, 62)
    img = page([(20, 15, 45, 65), (60, 15, 85, 65), comma, (120, 15, 145, 65)])
    classify = fake_classifier([(6, 0.9), (3, 0.9), (5, 0.9)])
    out = read_amount(img, classify)
    assert out["text"] == "635"
    assert classify.calls == [(3, 1, 28, 28)]


def test_strokes_of_one_digit_stacked_vertically_count_once():
    top, bottom = (30, 10, 55, 35), (32, 42, 52, 70)
    img = page([top, bottom, (100, 10, 125, 70)])
    out = read_amount(img, fake_classifier([(4, 0.9), (7, 0.9)]))
    assert out["text"] == "47"


def test_light_ink_on_dark_background_reads_the_same():
    blobs = [(20, 15, 45, 65), (70, 15, 95, 65)]
    out = read_amount(page(blobs, ink=255, paper=0), fake_classifier([(9, 0.9), (0, 0.9)]))
    assert out["text"] == "90"


def test_blank_crop_reads_nothing():
    out = read_amount(page([]), fake_classifier([]))
    assert out == {"text": "", "value": None, "confidence": 0.0, "digits": []}


def test_digit_boxes_are_fractions_of_the_crop():
    img = page([(20, 15, 45, 65)], size=(200, 100))
    box = read_amount(img, fake_classifier([(1, 0.9)]))["digits"][0]["box"]
    assert box == [0.1, 0.15, 0.23, 0.66]


def test_digit_input_is_a_centred_28_pixel_square_of_ink():
    x = digit_input(page([(80, 10, 100, 70)], size=(240, 80)))
    assert x.shape == (28, 28) and x.dtype == np.float32
    assert x.max() == 1.0 and x[0].max() == 0.0 and x[:, 0].max() == 0.0
    ys, xs = np.nonzero(x > 0.5)
    assert abs(ys.mean() - 13.5) < 1.5 and abs(xs.mean() - 13.5) < 1.5


def test_amount_in_a_shadow_is_read_as_dark_ink_on_grey_paper():
    """Phone photos: a shadow turns the paper grey. The ink is still the darker minority."""
    img = Image.new("L", (240, 80), 0)
    d = ImageDraw.Draw(img)
    for x in range(240):  # paper fading from light grey into shadow
        d.line((x, 0, x, 80), fill=150 - x // 3)
    for box in [(20, 15, 45, 65), (70, 15, 95, 65), (120, 15, 145, 65)]:
        d.rectangle(box, fill=20)
    out = read_amount(img, fake_classifier([(6, 0.9), (3, 0.9), (5, 0.9)]))
    assert out["text"] == "635"


def test_a_tall_comma_low_on_the_line_is_not_a_digit():
    comma = (100, 42, 106, 72)  # more than half a digit's height, but it starts below the middle of the line
    img = page([(20, 15, 45, 65), comma, (120, 15, 145, 65), (170, 15, 195, 65)])
    out = read_amount(img, fake_classifier([(5, 0.9), (8, 0.9), (7, 0.9)]))
    assert out["text"] == "587"


def test_touching_digits_are_cut_apart_at_the_thinnest_column():
    bridge = (45, 38, 60, 42)  # a pen stroke joining two wide digits: the pair is well over 1.6 times as wide as tall
    img = page([(10, 15, 45, 65), bridge, (60, 15, 95, 65), (130, 15, 155, 65)])
    classify = fake_classifier([(1, 0.9), (5, 0.9), (0, 0.9)])
    out = read_amount(img, classify)
    assert out["text"] == "150"
    assert classify.calls == [(3, 1, 28, 28)]


def test_a_single_wide_digit_is_not_cut():
    img = page([(20, 15, 80, 65), (100, 15, 140, 65)])  # a wide ০ next to a normal digit
    out = read_amount(img, fake_classifier([(0, 0.9), (4, 0.9)]))
    assert out["text"] == "04"


# --- whole-amount reader (CRNN + CTC) ---


def frames(*labels, p=0.9):
    """CTC frame probabilities: each frame puts p on its label (BLANK for none) and spreads the rest."""
    out = np.full((len(labels), 11), (1 - p) / 10, dtype=np.float32)
    for t, lab in enumerate(labels):
        out[t, BLANK if lab is None else lab] = p
    return out


def test_amount_input_keeps_aspect_and_puts_ink_high():
    img = page([(20, 15, 45, 65), (120, 15, 145, 65)], size=(240, 80))
    x = amount_input(img)
    assert x.shape == (HEIGHT, round(240 * HEIGHT / 80))
    assert x.dtype == np.float32 and 0 <= x.min() and x.max() <= 1
    assert x[HEIGHT // 2, round(30 * HEIGHT / 80)] > 0.8  # inside a stroke
    assert x[HEIGHT // 2, round(80 * HEIGHT / 80)] < 0.1  # paper between the strokes


def test_amount_input_of_blank_paper_has_no_ink():
    assert amount_input(page([])).max() < 0.1


def test_ctc_read_collapses_repeats_and_needs_a_blank_between_equal_digits():
    out = ctc_read(frames(None, 3, 3, None, 0, None, 0, None))
    assert out["text"] == "300"
    assert out["value"] == 300
    assert [d["digit"] for d in out["digits"]] == [3, 0, 0]


def test_ctc_read_boxes_span_the_frames_of_each_digit():
    out = ctc_read(frames(None, 3, 3, None, 0, None, None, None))
    assert out["digits"][0]["box"] == [0.125, 0.0, 0.375, 1.0]
    assert out["digits"][1]["box"] == [0.5, 0.0, 0.625, 1.0]


def test_ctc_read_confidence_is_the_weakest_digit():
    probs = np.concatenate([frames(None, 7, None), frames(4, None, p=0.6)])
    out = ctc_read(probs)
    assert out["text"] == "74"
    assert out["confidence"] == 0.6


def test_ctc_read_a_likely_missed_digit_lowers_confidence():
    probs = frames(None, 5, None, None, 2, None)
    probs[2] = 0.02
    probs[2, BLANK], probs[2, 8] = 0.52, 0.30  # the gap might hold an 8
    out = ctc_read(probs)
    assert out["text"] == "52"
    assert out["confidence"] == 0.52


def test_ctc_read_of_nothing_is_empty():
    assert ctc_read(frames(None, None, None)) == {"text": "", "value": None, "confidence": 0.0, "digits": []}


def test_read_whole_amount_runs_the_recogniser_once_on_the_whole_box():
    shapes = []

    def recognise(x):
        shapes.append(x.shape)
        return frames(None, 1, None, 5, None, 0, None, 0)

    out = read_whole_amount(page([(20, 15, 45, 65)], size=(240, 80)), recognise)
    assert shapes == [(1, 1, HEIGHT, round(240 * HEIGHT / 80))]
    assert out["text"] == "1500" and out["value"] == 1500
