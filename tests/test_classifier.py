import torch
from PIL import Image

from wildlife_ai.classifier import get_model_classes, predict_species


def test_predict_reports_missing_checkpoint(tmp_path):
    image = Image.new("RGB", (32, 32), color="green")
    result = predict_species(image, tmp_path / "missing.pth")
    assert result["mode"] == "unavailable"
    assert result["label"] == "Model not trained yet"
    assert result["confidence"] == 0.0


def test_get_model_classes_returns_empty_for_missing_checkpoint(tmp_path):
    assert get_model_classes(tmp_path / "missing.pth") == []


def test_get_model_classes_reads_checkpoint_labels(tmp_path):
    checkpoint = tmp_path / "model.pth"
    torch.save({"class_names": ["Ameiurus_melas", "Amia_calva"]}, checkpoint)
    assert get_model_classes(checkpoint) == ["Ameiurus_melas", "Amia_calva"]
