"""Image-classification interface.

This module currently returns a clearly labelled placeholder. A trained PyTorch
model will replace it in a later phase. Do not treat placeholder output as inference.
"""
from PIL import Image


def predict_species(image: Image.Image) -> dict:
    """Return a placeholder prediction until a real model is integrated."""
    if not isinstance(image, Image.Image):
        raise TypeError("image must be a PIL Image")

    return {
        "label": "African elephant",
        "confidence": 0.50,
        "mode": "demo",
        "note": (
            "Placeholder result. No trained image-classification model is loaded yet. "
            "The next ML phase will replace this implementation."
        ),
    }
