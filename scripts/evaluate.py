"""Evaluate a saved Wildlife AI checkpoint on a selected manifest split.

Example:
    python -m scripts.evaluate --checkpoint models/wildlife_efficientnet_b0_exp02.pth --split test
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import torch
from torch.utils.data import DataLoader
from torchvision import transforms
from torchvision.models import efficientnet_b0

from scripts.train import IMAGE_SIZE, MEAN, STD, WildlifeSplitDataset, calculate_metrics, read_split_rows, select_device


def build_prediction_records(rows, class_names, predictions, confidences):
    """Build portable per-image prediction records for CSV export."""
    if not (len(rows) == len(predictions) == len(confidences)):
        raise ValueError("Rows, predictions, and confidences must have equal lengths.")
    records = []
    for row, predicted_index, confidence in zip(rows, predictions, confidences):
        if not 0 <= int(predicted_index) < len(class_names):
            raise ValueError(f"Prediction index is outside the class list: {predicted_index}")
        predicted = class_names[int(predicted_index)]
        records.append({
            "image_path": row["image_path"],
            "actual_class": row["class_name"],
            "predicted_class": predicted,
            "confidence": float(confidence),
            "correct": predicted == row["class_name"],
        })
    return records


def evaluate_checkpoint(
    checkpoint_path: Path,
    manifest_path: Path,
    data_root: Path,
    split: str = "test",
    device_name: str = "auto",
    batch_size: int = 16,
):
    """Run deterministic inference and return metrics plus per-image predictions."""
    if split not in {"train", "val", "test"}:
        raise ValueError("split must be train, val, or test")
    if batch_size < 1:
        raise ValueError("batch_size must be positive")
    if not checkpoint_path.is_file():
        raise FileNotFoundError(f"Checkpoint not found: {checkpoint_path}")

    checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=True)
    class_names = checkpoint.get("class_names")
    if not isinstance(class_names, list) or not class_names:
        raise ValueError("Checkpoint does not contain a valid class_names list.")

    rows = [row for row in read_split_rows(manifest_path) if row["split"] == split]
    if not rows:
        raise ValueError(f"No {split} rows found in manifest.")
    unknown = sorted({row["class_name"] for row in rows} - set(class_names))
    if unknown:
        raise ValueError(f"Manifest contains classes missing from checkpoint: {unknown}")

    device = select_device(device_name)
    model = efficientnet_b0(weights=None)
    model.classifier[1] = torch.nn.Linear(model.classifier[1].in_features, len(class_names))
    model.load_state_dict(checkpoint["model_state_dict"])
    model.to(device).eval()

    transform = transforms.Compose([
        transforms.Resize(256),
        transforms.CenterCrop(IMAGE_SIZE),
        transforms.ToTensor(),
        transforms.Normalize(MEAN, STD),
    ])
    class_to_idx = {name: index for index, name in enumerate(class_names)}
    dataset = WildlifeSplitDataset(rows, data_root, class_to_idx, transform)
    loader = DataLoader(dataset, batch_size=batch_size, shuffle=False, num_workers=0)

    targets, predictions, confidences = [], [], []
    with torch.inference_mode():
        for images, labels in loader:
            logits = model(images.to(device))
            scores = torch.softmax(logits, dim=1)
            values, indices = scores.max(dim=1)
            targets.extend(labels.tolist())
            predictions.extend(indices.cpu().tolist())
            confidences.extend(values.cpu().tolist())

    metrics = calculate_metrics(targets, predictions, len(class_names))
    records = build_prediction_records(rows, class_names, predictions, confidences)
    metrics["loss"] = None
    metrics["sample_count"] = len(rows)
    metrics["split"] = split
    return metrics, records


def main():
    parser = argparse.ArgumentParser(description="Evaluate a saved Wildlife AI checkpoint.")
    parser.add_argument("--checkpoint", type=Path, default=Path("models/wildlife_efficientnet_b0.pth"))
    parser.add_argument("--manifest", type=Path, default=Path("data/processed/splits.csv"))
    parser.add_argument("--data-root", type=Path, default=Path("data"))
    parser.add_argument("--split", choices=["train", "val", "test"], default="test")
    parser.add_argument("--device", choices=["auto", "mps", "cuda", "cpu"], default="auto")
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--output-dir", type=Path, default=Path("reports/evaluation"))
    args = parser.parse_args()
    if args.batch_size < 1:
        parser.error("--batch-size must be positive.")

    metrics, records = evaluate_checkpoint(
        args.checkpoint, args.manifest, args.data_root,
        split=args.split, device_name=args.device, batch_size=args.batch_size,
    )
    args.output_dir.mkdir(parents=True, exist_ok=True)
    metrics_path = args.output_dir / f"{args.split}_metrics.json"
    predictions_path = args.output_dir / f"{args.split}_predictions.csv"
    metrics_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    with predictions_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=["image_path", "actual_class", "predicted_class", "confidence", "correct"],
        )
        writer.writeheader()
        writer.writerows(records)

    print(f"Split: {args.split} | samples: {metrics['sample_count']}")
    print(f"Accuracy: {metrics['accuracy']:.2%}")
    print(f"Macro precision: {metrics['macro_precision']:.2%}")
    print(f"Macro recall: {metrics['macro_recall']:.2%}")
    print(f"Macro F1: {metrics['macro_f1']:.2%}")
    print(f"Metrics: {metrics_path}")
    print(f"Predictions: {predictions_path}")


if __name__ == "__main__":
    main()
