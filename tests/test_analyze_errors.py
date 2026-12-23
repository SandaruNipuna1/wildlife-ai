import json

import pytest
import torch

from scripts.analyze_errors import analyze


def test_analyze_returns_weak_classes_and_confusions(tmp_path):
    checkpoint = tmp_path / "model.pth"
    metrics = tmp_path / "metrics.json"
    torch.save({"class_names": ["owl", "fox"]}, checkpoint)
    metrics.write_text(json.dumps({
        "test": {"confusion_matrix": [[1, 1], [0, 2]]}
    }), encoding="utf-8")

    classes, confusions = analyze(checkpoint, metrics, limit=5)

    assert classes[0]["class_name"] == "owl"
    assert classes[0]["recall"] == pytest.approx(0.5)
    assert confusions == [{"actual": "owl", "predicted": "fox", "count": 1}]
