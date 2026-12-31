import pytest

from scripts.evaluate import build_prediction_records


def test_build_prediction_records():
    rows = [
        {"image_path": "raw/fox/1.jpg", "class_name": "fox"},
        {"image_path": "raw/owl/2.jpg", "class_name": "owl"},
    ]
    records = build_prediction_records(rows, ["fox", "owl"], [0, 0], [0.9, 0.7])
    assert records[0]["correct"] is True
    assert records[1]["predicted_class"] == "fox"
    assert records[1]["correct"] is False
    assert records[1]["confidence"] == pytest.approx(0.7)


def test_prediction_records_reject_mismatched_lengths():
    with pytest.raises(ValueError, match="equal lengths"):
        build_prediction_records([{"image_path": "x", "class_name": "fox"}], ["fox"], [], [])
