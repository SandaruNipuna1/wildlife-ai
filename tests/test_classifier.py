from PIL import Image

from wildlife_ai.classifier import predict_species


def test_predict_reports_missing_checkpoint(tmp_path):
    image = Image.new("RGB", (32, 32), color="green")
    result = predict_species(image, tmp_path / "missing.pth")
    assert result["mode"] == "unavailable"
    assert result["label"] == "Model not trained yet"
    assert result["confidence"] == 0.0
