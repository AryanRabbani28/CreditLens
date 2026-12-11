import pytest

from eval.metrics import category_report, duplicate_pairs, macro_f1, pair_scores

# true: BI BI CI CI O O ; pred: BI CI CI CI O BI
# business_income: tp=1, predicted 2, true 2 -> P 0.5, R 0.5, F1 0.5
# cash_in:         tp=2, predicted 3, true 2 -> P 2/3, R 1.0, F1 0.8
# other:           tp=1, predicted 1, true 2 -> P 1.0, R 0.5, F1 2/3
TRUE = ["business_income", "business_income", "cash_in", "cash_in", "other", "other"]
PRED = ["business_income", "cash_in", "cash_in", "cash_in", "other", "business_income"]


def test_category_report_hand_computed():
    r = category_report(TRUE, PRED)
    assert set(r) == {"business_income", "cash_in", "other"}
    assert r["business_income"] == pytest.approx(
        {"precision": 0.5, "recall": 0.5, "f1": 0.5, "support": 2}
    )
    assert r["cash_in"] == pytest.approx(
        {"precision": 2 / 3, "recall": 1.0, "f1": 0.8, "support": 2}
    )
    assert r["other"] == pytest.approx(
        {"precision": 1.0, "recall": 0.5, "f1": 2 / 3, "support": 2}
    )


def test_category_only_predicted_scores_zero_with_zero_support():
    r = category_report(["other"], ["cash_out"])
    assert r["cash_out"] == {"precision": 0.0, "recall": 0.0, "f1": 0.0, "support": 0}


def test_macro_f1_is_mean_of_category_f1():
    assert macro_f1(TRUE, PRED) == pytest.approx((0.5 + 0.8 + 2 / 3) / 3)


def test_perfect_predictions_give_macro_f1_one():
    assert macro_f1(TRUE, TRUE) == 1.0


def test_macro_f1_empty_raises():
    with pytest.raises(ValueError):
        macro_f1([], [])


def test_unknown_label_raises_naming_it():
    with pytest.raises(ValueError, match="bogus"):
        category_report(["other"], ["bogus"])


def test_length_mismatch_raises():
    with pytest.raises(ValueError):
        category_report(["other"], ["other", "other"])


def test_duplicate_pairs_are_unordered():
    a = [{"doc_id": "d1", "page": 1, "row": 0, "duplicate_of": "d2:1:3"}]
    b = [{"doc_id": "d2", "page": 1, "row": 3, "duplicate_of": "d1:1:0"}]
    assert duplicate_pairs(a) == duplicate_pairs(b) == {frozenset({"d1:1:0", "d2:1:3"})}


def test_duplicate_pairs_skips_empty_duplicate_of():
    rows = [{"doc_id": "d1", "page": 1, "row": 0, "duplicate_of": ""}]
    assert duplicate_pairs(rows) == set()


def test_pair_scores_one_right_one_wrong():
    true = {frozenset({"a", "b"})}
    pred = {frozenset({"a", "b"}), frozenset({"a", "c"})}
    s = pair_scores(true, pred)
    assert s["precision"] == pytest.approx(0.5)
    assert s["recall"] == pytest.approx(1.0)
    assert s["f1"] == pytest.approx(2 / 3)


def test_pair_scores_both_empty_is_perfect():
    s = pair_scores(set(), set())
    assert (s["precision"], s["recall"], s["f1"]) == (1.0, 1.0, 1.0)


def test_pair_scores_nothing_predicted_but_pairs_exist():
    s = pair_scores({frozenset({"a", "b"})}, set())
    assert (s["precision"], s["recall"], s["f1"]) == (0.0, 0.0, 0.0)
