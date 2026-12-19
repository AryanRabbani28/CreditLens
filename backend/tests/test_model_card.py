import json

from fastapi.testclient import TestClient

from app.main import app
from app.routers import model_card

client = TestClient(app)

RESULTS = {  # shape written by eval/run.py; numbers made up for the mapping test
    "synthetic": True, "evaluatedAt": "2026-12-18", "engineCommit": "abc1234", "engineClean": True,
    "seeds": [5, 9], "borrowersPerSeed": 3, "dataStart": "2025-12-01", "dataEnd": "2026-12-13",
    "borrowers": 15, "weeks": 810, "model": {"id": "residual_quantile", "version": "0.1"},
    "forecast": {
        "n": 7290,
        "mae": {"recent_median": {"1-4": 2755.33, "5-12": 2758.67},
                "seasonal_naive_event": {"1-4": 2780.46, "5-12": 2778.89},
                "residual_quantile_p50": {"1-4": 2780.46, "5-12": 2778.89}},
        "coverage": {"p25": 0.321, "p50": 0.508, "p75": 0.719},
    },
    "pressure": {"p25": {"1-4": {"recall": 0.772, "precision": 0.384, "pressureWeeks": 1826, "flaggedWeeks": 3671}},
                 "recent_median": {"1-4": {"recall": None, "precision": None, "pressureWeeks": 0, "flaggedWeeks": 0}}},
}  # fmt: skip


def test_measured_results_map_to_the_model_card(tmp_path, monkeypatch):
    path = tmp_path / "results.json"
    path.write_text(json.dumps(RESULTS), encoding="utf-8")
    monkeypatch.setattr(model_card, "RESULTS", path)
    card = client.get("/model-card").json()
    assert card["synthetic"] is True
    assert (card["evaluatedAt"], card["commit"], card["engineClean"]) == ("2026-12-18", "abc1234", True)
    assert (card["borrowers"], card["weeks"], card["forecastPoints"]) == (15, 810, 7290)
    assert card["seeds"] == [5, 9]
    assert {"modelId": "recent_median", "horizon": "5-12", "metric": "mae_bdt", "value": 2758.67} in card["accuracy"]
    assert len(card["accuracy"]) == 6
    # observed = share of held-out weeks with actual income above the quantile, so 1 - coverage
    assert card["calibration"] == [
        {"quantile": "p25", "target": 0.75, "observed": 0.679},
        {"quantile": "p50", "target": 0.5, "observed": 0.492},
        {"quantile": "p75", "target": 0.25, "observed": 0.281},
    ]
    assert {"rule": "p25", "horizon": "1-4", "recall": 0.772, "precision": 0.384,
            "pressureWeeks": 1826, "flaggedWeeks": 3671} in card["pressure"]  # fmt: skip
    assert {"rule": "recent_median", "horizon": "1-4", "recall": None, "precision": None,
            "pressureWeeks": 0, "flaggedWeeks": 0} in card["pressure"]  # fmt: skip
    assert [m["id"] for m in card["models"]] == ["recent_median", "seasonal_naive_event", "residual_quantile_p50"]
    assert card["models"][2] == {"id": "residual_quantile_p50", "kind": "quantile", "version": "0.1"}


def test_without_results_the_card_says_pending_and_shows_no_numbers(tmp_path, monkeypatch):
    monkeypatch.setattr(model_card, "RESULTS", tmp_path / "missing.json")
    card = client.get("/model-card").json()
    assert card["synthetic"] is True
    assert card["evaluatedAt"] is None and card["commit"] is None
    assert card["accuracy"] == card["calibration"] == card["pressure"] == []
    assert card["borrowers"] == card["forecastPoints"] == 0
    assert len(card["models"]) == 3  # what will be compared is known before it is measured


def test_the_saved_results_file_serves(monkeypatch):
    if not model_card.RESULTS.exists():
        return
    card = client.get("/model-card").json()
    assert card["synthetic"] is True and card["evaluatedAt"] and card["borrowers"] > 0
    assert len(card["accuracy"]) == 6 and len(card["calibration"]) == 3
    mock = model_card.RESULTS.parents[2] / "frontend" / "lib" / "data" / "model-card.json"
    if mock.exists():  # the offline demo shows the same measured numbers
        assert json.loads(mock.read_text(encoding="utf-8")) == card


def reader_files(folder, real=True, amounts=True):
    (folder / "bangla_digits.json").write_text(json.dumps({"test_accuracy": 0.9817}), encoding="utf-8")
    if amounts:
        (folder / "bangla_amounts.json").write_text(json.dumps({"test_exact": 0.9367}), encoding="utf-8")
    if real:
        (folder / "halkhata_real_test.json").write_text(json.dumps({
            "evaluated_at": "2026-12-20", "pages": 3, "amounts": 27,
            "readers": [{"model": "bangla_digits", "exact": 16, "confident": 17, "confident_right": 15},
                        {"model": "bangla_amounts", "exact": 23, "confident": 21, "confident_right": 20}]}), encoding="utf-8")


def test_ledger_reader_results_on_the_card(tmp_path, monkeypatch):
    reader_files(tmp_path)
    monkeypatch.setattr(model_card, "READER_MODELS", tmp_path)
    r = client.get("/model-card").json()["ledgerReader"]
    assert (r["evaluatedAt"], r["pages"], r["amounts"]) == ("2026-12-20", 3, 27)
    assert r["readers"] == [
        {"model": "bangla_amounts", "inUse": True, "testUnit": "amount", "test": 0.9367,
         "realExact": 23, "realConfident": 21, "realConfidentRight": 20},
        {"model": "bangla_digits", "inUse": False, "testUnit": "digit", "test": 0.9817,
         "realExact": 16, "realConfident": 17, "realConfidentRight": 15},
    ]


def test_ledger_reader_without_a_real_test_shows_no_real_numbers(tmp_path, monkeypatch):
    reader_files(tmp_path, real=False, amounts=False)
    monkeypatch.setattr(model_card, "READER_MODELS", tmp_path)
    r = client.get("/model-card").json()["ledgerReader"]
    assert r["evaluatedAt"] is None and r["amounts"] == 0
    assert r["readers"] == [{"model": "bangla_digits", "inUse": True, "testUnit": "digit", "test": 0.9817,
                             "realExact": None, "realConfident": None, "realConfidentRight": None}]


def test_no_reader_models_no_reader_section(tmp_path, monkeypatch):
    monkeypatch.setattr(model_card, "READER_MODELS", tmp_path)
    monkeypatch.setattr(model_card, "RESULTS", tmp_path / "missing.json")
    assert client.get("/model-card").json()["ledgerReader"] is None
