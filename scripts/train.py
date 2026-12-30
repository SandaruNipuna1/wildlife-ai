"""Train and evaluate an EfficientNet-B0 wildlife classifier."""
from __future__ import annotations

import argparse
import csv
import json
import random
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from torch import nn
from torch.utils.data import DataLoader, Dataset
from torchvision import transforms
from torchvision.models import EfficientNet_B0_Weights, efficientnet_b0

IMAGE_SIZE = 224
MEAN = (0.485, 0.456, 0.406)
STD = (0.229, 0.224, 0.225)


class WildlifeSplitDataset(Dataset):
    """Read image paths and labels from the project's split CSV."""

    def __init__(self, rows, data_root: Path, class_to_idx: dict[str, int], transform):
        self.rows = rows
        self.data_root = data_root
        self.class_to_idx = class_to_idx
        self.transform = transform

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, index):
        row = self.rows[index]
        image_path = self.data_root / row["image_path"]
        with Image.open(image_path) as source:
            image = source.convert("RGB")
        return self.transform(image), self.class_to_idx[row["class_name"]]


def read_split_rows(manifest: Path):
    with manifest.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    required = {"image_path", "class_name", "split"}
    if not rows or not required.issubset(rows[0]):
        raise ValueError(f"Split manifest must contain columns: {sorted(required)}")
    invalid = sorted({row["split"] for row in rows} - {"train", "val", "test"})
    if invalid:
        raise ValueError(f"Unknown split names: {invalid}")
    return rows


def select_device(requested: str) -> torch.device:
    if requested == "auto":
        if torch.backends.mps.is_available():
            return torch.device("mps")
        if torch.cuda.is_available():
            return torch.device("cuda")
        return torch.device("cpu")
    device = torch.device(requested)
    if device.type == "mps" and not torch.backends.mps.is_available():
        raise RuntimeError("MPS was requested but is not available in this PyTorch environment.")
    if device.type == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA was requested but is not available.")
    return device


def calculate_metrics(targets, predictions, class_count):
    confusion = np.zeros((class_count, class_count), dtype=np.int64)
    for target, prediction in zip(targets, predictions):
        confusion[target, prediction] += 1
    true_positive = np.diag(confusion).astype(float)
    precision = true_positive / np.maximum(confusion.sum(axis=0), 1)
    recall = true_positive / np.maximum(confusion.sum(axis=1), 1)
    f1 = 2 * precision * recall / np.maximum(precision + recall, 1e-12)
    total = int(confusion.sum())
    return {
        "accuracy": float(true_positive.sum() / max(total, 1)),
        "macro_precision": float(precision.mean()),
        "macro_recall": float(recall.mean()),
        "macro_f1": float(f1.mean()),
        "confusion_matrix": confusion.tolist(),
    }


def evaluate(model, loader, criterion, device, class_count):
    model.eval()
    total_loss = 0.0
    targets, predictions = [], []
    with torch.inference_mode():
        for images, labels in loader:
            images, labels = images.to(device), labels.to(device)
            logits = model(images)
            total_loss += criterion(logits, labels).item() * labels.size(0)
            targets.extend(labels.cpu().tolist())
            predictions.extend(logits.argmax(dim=1).cpu().tolist())
    metrics = calculate_metrics(targets, predictions, class_count)
    metrics["loss"] = total_loss / max(len(loader.dataset), 1)
    return metrics


def main():
    parser = argparse.ArgumentParser(description="Train Wildlife AI EfficientNet-B0.")
    parser.add_argument("--data-root", type=Path, default=Path("data"))
    parser.add_argument("--manifest", type=Path, default=Path("data/processed/splits.csv"))
    parser.add_argument("--output", type=Path, default=Path("models/wildlife_efficientnet_b0.pth"))
    parser.add_argument("--epochs", type=int, default=12)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--learning-rate", type=float, default=0.0001)
    parser.add_argument("--patience", type=int, default=4)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--device", choices=["auto", "mps", "cuda", "cpu"], default="auto")
    parser.add_argument("--no-pretrained", action="store_true", help="Do not download ImageNet pretrained weights.")
    parser.add_argument("--experiment-02", action="store_true", help="Use stronger augmentation, label smoothing, and a lower learning rate for a separate comparison run.")
    args = parser.parse_args()

    if args.epochs < 1 or args.batch_size < 1 or args.patience < 1:
        parser.error("epochs, batch-size, and patience must be positive.")

    random.seed(args.seed)
    np.random.seed(args.seed)
    torch.manual_seed(args.seed)
    device = select_device(args.device)
    print(f"Training device: {device}")

    rows = read_split_rows(args.manifest)
    class_names = sorted({row["class_name"] for row in rows})
    class_to_idx = {name: index for index, name in enumerate(class_names)}
    split_rows = {name: [row for row in rows if row["split"] == name] for name in ("train", "val", "test")}
    if any(not split_rows[name] for name in split_rows):
        raise ValueError("The split manifest must contain train, val, and test images.")

    if args.experiment_02:
        train_transform = transforms.Compose([
            transforms.RandomResizedCrop(IMAGE_SIZE, scale=(0.65, 1.0)),
            transforms.RandomHorizontalFlip(),
            transforms.RandomRotation(12),
            transforms.ColorJitter(brightness=0.20, contrast=0.20, saturation=0.20),
            transforms.ToTensor(),
            transforms.Normalize(MEAN, STD),
            transforms.RandomErasing(p=0.15, scale=(0.02, 0.12)),
        ])
        effective_learning_rate = args.learning_rate * 0.5
        criterion = nn.CrossEntropyLoss(label_smoothing=0.1)
        print("Experiment 02: stronger augmentation + label smoothing")
    else:
        train_transform = transforms.Compose([
            transforms.RandomResizedCrop(IMAGE_SIZE, scale=(0.75, 1.0)),
            transforms.RandomHorizontalFlip(),
            transforms.ColorJitter(brightness=0.15, contrast=0.15, saturation=0.15),
            transforms.ToTensor(),
            transforms.Normalize(MEAN, STD),
        ])
        effective_learning_rate = args.learning_rate
        criterion = nn.CrossEntropyLoss()
    evaluation_transform = transforms.Compose([
        transforms.Resize(256),
        transforms.CenterCrop(IMAGE_SIZE),
        transforms.ToTensor(),
        transforms.Normalize(MEAN, STD),
    ])

    datasets = {
        "train": WildlifeSplitDataset(split_rows["train"], args.data_root, class_to_idx, train_transform),
        "val": WildlifeSplitDataset(split_rows["val"], args.data_root, class_to_idx, evaluation_transform),
        "test": WildlifeSplitDataset(split_rows["test"], args.data_root, class_to_idx, evaluation_transform),
    }
    loaders = {
        "train": DataLoader(datasets["train"], batch_size=args.batch_size, shuffle=True, num_workers=0),
        "val": DataLoader(datasets["val"], batch_size=args.batch_size, shuffle=False, num_workers=0),
        "test": DataLoader(datasets["test"], batch_size=args.batch_size, shuffle=False, num_workers=0),
    }
    print("Class count:", len(class_names))
    print("Split sizes:", {name: len(dataset) for name, dataset in datasets.items()})

    weights = None if args.no_pretrained else EfficientNet_B0_Weights.DEFAULT
    model = efficientnet_b0(weights=weights)
    model.classifier[1] = nn.Linear(model.classifier[1].in_features, len(class_names))
    model.to(device)

    # Use label smoothing only for gradient updates. Keep validation/test loss
    # on standard cross-entropy so reported losses remain interpretable.
    evaluation_criterion = nn.CrossEntropyLoss()
    optimizer = torch.optim.AdamW(model.parameters(), lr=effective_learning_rate, weight_decay=0.0001)
    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(optimizer, mode="max", factor=0.3, patience=2)

    best_accuracy = -1.0
    best_state = None
    epochs_without_improvement = 0
    history = []

    for epoch in range(1, args.epochs + 1):
        model.train()
        running_loss = 0.0
        correct = 0
        seen = 0
        for images, labels in loaders["train"]:
            images, labels = images.to(device), labels.to(device)
            optimizer.zero_grad(set_to_none=True)
            logits = model(images)
            loss = criterion(logits, labels)
            loss.backward()
            optimizer.step()
            running_loss += loss.item() * labels.size(0)
            correct += (logits.argmax(dim=1) == labels).sum().item()
            seen += labels.size(0)

        train_loss = running_loss / max(seen, 1)
        train_accuracy = correct / max(seen, 1)
        val_metrics = evaluate(model, loaders["val"], evaluation_criterion, device, len(class_names))
        scheduler.step(val_metrics["accuracy"])
        history.append({
            "epoch": epoch,
            "train_loss": train_loss,
            "train_accuracy": train_accuracy,
            "val_loss": val_metrics["loss"],
            "val_accuracy": val_metrics["accuracy"],
            "val_macro_f1": val_metrics["macro_f1"],
        })
        print(
            f"Epoch {epoch:02d}/{args.epochs} | train loss {train_loss:.4f} "
            f"acc {train_accuracy:.3f} | val loss {val_metrics['loss']:.4f} "
            f"acc {val_metrics['accuracy']:.3f} macro-F1 {val_metrics['macro_f1']:.3f}"
        )

        if val_metrics["accuracy"] > best_accuracy:
            best_accuracy = val_metrics["accuracy"]
            best_state = {key: value.detach().cpu().clone() for key, value in model.state_dict().items()}
            epochs_without_improvement = 0
        else:
            epochs_without_improvement += 1
            if epochs_without_improvement >= args.patience:
                print("Early stopping: validation accuracy did not improve.")
                break

    if best_state is None:
        raise RuntimeError("Training did not produce a model checkpoint.")

    model.load_state_dict(best_state)
    model.to(device)
    test_metrics = evaluate(model, loaders["test"], evaluation_criterion, device, len(class_names))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    checkpoint = {
        "architecture": "efficientnet_b0",
        "class_names": class_names,
        "class_to_idx": class_to_idx,
        "image_size": IMAGE_SIZE,
        "mean": MEAN,
        "std": STD,
        "model_state_dict": best_state,
        "best_validation_accuracy": best_accuracy,
        "test_metrics": test_metrics,
        "training_config": {
            "epochs_requested": args.epochs,
            "batch_size": args.batch_size,
            "learning_rate": effective_learning_rate,
            "experiment_02": args.experiment_02,
            "seed": args.seed,
            "pretrained": not args.no_pretrained,
            "device": str(device),
        },
    }
    torch.save(checkpoint, args.output)
    report_path = args.output.with_suffix(".metrics.json")
    report_path.write_text(json.dumps({"history": history, "test": test_metrics}, indent=2), encoding="utf-8")

    print(f"Best validation accuracy: {best_accuracy:.4f}")
    print("Test metrics:", {key: value for key, value in test_metrics.items() if key != "confusion_matrix"})
    print(f"Checkpoint saved to: {args.output}")
    print(f"Metrics saved to: {report_path}")


if __name__ == "__main__":
    main()
