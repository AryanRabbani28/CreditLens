from datetime import date

from app.engine.changes import what_changed

ROW = {"kind": "statement_row", "documentId": "d", "page": 1, "rowIndex": 0, "bbox": [0, 0, 1, 1]}
MODEL = {"kind": "model", "modelId": "m", "version": "1", "quantile": "p25", "inputs": [], "assumptions": []}


def snap(newest, recommended, capacity, pressure):
    return {"newest": newest, "recommended": recommended, "capacity": capacity, "pressure": pressure,
            "refs": {"recommended": [MODEL], "capacity": [MODEL], "pressure": []}}


def test_better_week_reads_positive_and_fewer_pressure_weeks_is_not_critical():
    c = {x["key"]: x for x in what_changed(snap(date(2026, 12, 13), 100_000, 80_000, 2),
                                           snap(date(2026, 12, 20), 120_000, 90_000, 1), date(2026, 12, 28), [ROW])}
    assert c["recommended"]["tone"] == c["capacity"]["tone"] == c["pressure"]["tone"] == "positive"
    assert (c["recommended"]["before"]["en"], c["recommended"]["after"]["bn"]) == ("BDT 1,000", "BDT ১,২০০")
    assert c["pressure"]["refs"] == [MODEL]  # no alert left: falls back to the forecast model
    assert c["capacity"]["refs"] == [MODEL, ROW]


def test_insufficient_evidence_and_no_agreed_schedule():
    c = what_changed(snap(date(2026, 12, 13), None, None, None), snap(date(2026, 12, 20), None, None, 0),
                     date(2026, 12, 28), [ROW])
    assert [x["key"] for x in c] == ["records", "recommended", "capacity"]
    assert c[1]["after"]["en"] == "Insufficient evidence" and c[1]["tone"] == "info"
    assert c[1]["refs"] == [MODEL]
