from app.engine.categories import CATEGORIES


def _ratio(num: float, den: float) -> float:
    return num / den if den else 0.0


def _f1(precision: float, recall: float) -> float:
    return _ratio(2 * precision * recall, precision + recall)


def category_report(y_true: list[str], y_pred: list[str]) -> dict[str, dict[str, float]]:
    """Per-category precision, recall, f1 and support for categories seen in y_true or y_pred.

    support is an int (count in y_true). A ratio with a zero denominator is 0.0.
    """
    if len(y_true) != len(y_pred):
        raise ValueError(f"length mismatch: {len(y_true)} true vs {len(y_pred)} predicted")
    for label in (*y_true, *y_pred):
        if label not in CATEGORIES:
            raise ValueError(f"unknown category: {label!r}")
    report = {}
    for c in CATEGORIES:
        support = y_true.count(c)
        predicted = y_pred.count(c)
        if not support and not predicted:
            continue
        tp = sum(t == c and p == c for t, p in zip(y_true, y_pred))
        precision, recall = _ratio(tp, predicted), _ratio(tp, support)
        report[c] = {
            "precision": precision,
            "recall": recall,
            "f1": _f1(precision, recall),
            "support": support,
        }
    return report


def macro_f1(y_true: list[str], y_pred: list[str]) -> float:
    """Mean f1 over the categories in category_report."""
    if not y_true and not y_pred:
        raise ValueError("empty input")
    report = category_report(y_true, y_pred)
    return sum(r["f1"] for r in report.values()) / len(report)


def duplicate_pairs(rows: list[dict]) -> set[frozenset[str]]:
    """Unordered {row_id, duplicate_of} pairs; row_id is 'doc_id:page:row'."""
    return {
        frozenset({f"{r['doc_id']}:{r['page']}:{r['row']}", r["duplicate_of"]})
        for r in rows
        if r["duplicate_of"]
    }


def pair_scores(
    true_pairs: set[frozenset[str]], pred_pairs: set[frozenset[str]]
) -> dict[str, float]:
    """Precision, recall, f1 over pair sets. An empty side scores 1.0 only if both are empty."""
    hits = len(true_pairs & pred_pairs)
    both_empty = not true_pairs and not pred_pairs
    precision = _ratio(hits, len(pred_pairs)) if pred_pairs else float(both_empty)
    recall = _ratio(hits, len(true_pairs)) if true_pairs else float(both_empty)
    return {"precision": precision, "recall": recall, "f1": _f1(precision, recall)}
