"""Summarize per-class metrics and the largest confusions from a training report."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import torch


def analyze(checkpoint_path: Path, metrics_path: Path, limit: int = 10):
    checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=True)
    report = json.loads(metrics_path.read_text(encoding="utf-8"))
    names = checkpoint["class_names"]
    matrix = np.asarray(report["test"]["confusion_matrix"], dtype=int)
    if matrix.shape != (len(names), len(names)):
        raise ValueError("Confusion matrix dimensions do not match checkpoint class names.")

    true_positive = np.diag(matrix)
    actual = matrix.sum(axis=1)
    predicted = matrix.sum(axis=0)
    precision = true_positive / np.maximum(predicted, 1)
    recall = true_positive / np.maximum(actual, 1)
    f1 = 2 * precision * recall / np.maximum(precision + recall, 1e-12)

    classes = []
    for index, name in enumerate(names):
        classes.append({
            "class_name": name,
            "support": int(actual[index]),
            "correct": int(true_positive[index]),
            "precision": float(precision[index]),
            "recall": float(recall[index]),
            "f1": float(f1[index]),
        })

    confusions = []
    for actual_index in range(len(names)):
        for predicted_index in range(len(names)):
            if actual_index != predicted_index and matrix[actual_index, predicted_index] > 0:
                confusions.append({
                    "actual": names[actual_index],
                    "predicted": names[predicted_index],
                    "count": int(matrix[actual_index, predicted_index]),
                })
    confusions.sort(key=lambda item: item["count"], reverse=True)
    return sorted(classes, key=lambda item: (item["recall"], item["f1"])), confusions[:limit]


def main():
    parser = argparse.ArgumentParser(description="Analyze Wildlife AI per-class test errors.")
    parser.add_argument("--checkpoint", type=Path, default=Path("models/wildlife_efficientnet_b0.pth"))
    parser.add_argument("--metrics", type=Path, default=Path("models/wildlife_efficientnet_b0.metrics.json"))
    parser.add_argument("--limit", type=int, default=10)
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit must be positive")

    classes, confusions = analyze(args.checkpoint, args.metrics, args.limit)
    print("\nWEAKEST SPECIES (sorted by recall)")
    print("-" * 82)
    for item in classes:
        print(
            f"{item['class_name']:34} "
            f"correct {item['correct']:>2}/{item['support']:<2} "
            f"precision {item['precision']:.1%} "
            f"recall {item['recall']:.1%} "
            f"F1 {item['f1']:.1%}"
        )

    print("\nMOST COMMON MISCLASSIFICATIONS")
    print("-" * 82)
    if not confusions:
        print("No misclassifications found.")
    for item in confusions:
        print(f"{item['actual']} -> {item['predicted']}: {item['count']} image(s)")


if __name__ == "__main__":
    main()
