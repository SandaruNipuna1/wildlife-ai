"""Generate a class-balanced review sheet of held-out test images and model errors."""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

import torch
from PIL import Image, ImageDraw

from scripts.train import IMAGE_SIZE, MEAN, STD, select_device
from torchvision import transforms
from torchvision.models import efficientnet_b0


def read_rows(path: Path):
    with path.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    return [row for row in rows if row["split"] == "test"]


def main():
    parser = argparse.ArgumentParser(description="Create a visual review sheet for test predictions.")
    parser.add_argument("--data-root", type=Path, default=Path("data"))
    parser.add_argument("--manifest", type=Path, default=Path("data/processed/splits.csv"))
    parser.add_argument("--checkpoint", type=Path, default=Path("models/wildlife_efficientnet_b0.pth"))
    parser.add_argument("--output-dir", type=Path, default=Path("reports/model_review"))
    parser.add_argument("--device", choices=["auto", "mps", "cuda", "cpu"], default="auto")
    args = parser.parse_args()

    checkpoint = torch.load(args.checkpoint, map_location="cpu", weights_only=True)
    class_names = checkpoint["class_names"]
    class_to_idx = {name: index for index, name in enumerate(class_names)}
    device = select_device(args.device)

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

    args.output_dir.mkdir(parents=True, exist_ok=True)
    output_rows = []
    review_items = []
    with torch.inference_mode():
        for row in read_rows(args.manifest):
            path = args.data_root / row["image_path"]
            with Image.open(path) as source:
                image = source.convert("RGB")
            tensor = transform(image).unsqueeze(0).to(device)
            scores = torch.softmax(model(tensor)[0], dim=0)
            confidence, predicted_idx = scores.max(dim=0)
            predicted_name = class_names[int(predicted_idx.item())]
            true_name = row["class_name"]
            correct = predicted_name == true_name

            output_rows.append({
                "image_path": row["image_path"],
                "true_class": true_name,
                "predicted_class": predicted_name,
                "confidence": round(float(confidence.item()), 6),
                "correct": correct,
            })
            if not correct:
                review_items.append((path, true_name, predicted_name, float(confidence.item())))

    report_path = args.output_dir / "test_predictions.csv"
    with report_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=["image_path", "true_class", "predicted_class", "confidence", "correct"])
        writer.writeheader()
        writer.writerows(output_rows)

    # Produce contact sheets of up to 30 mistakes per page for convenient manual inspection.
    page_size = 30
    for page_number, offset in enumerate(range(0, len(review_items), page_size), start=1):
        page_items = review_items[offset:offset + page_size]
        columns, cell_width, cell_height = 5, 220, 205
        rows_count = (len(page_items) + columns - 1) // columns
        sheet = Image.new("RGB", (columns * cell_width, rows_count * cell_height), "white")
        draw = ImageDraw.Draw(sheet)
        for index, (path, true_name, predicted_name, confidence) in enumerate(page_items):
            with Image.open(path) as source:
                thumbnail = source.convert("RGB")
                thumbnail.thumbnail((cell_width - 12, 145))
            x = (index % columns) * cell_width
            y = (index // columns) * cell_height
            sheet.paste(thumbnail, (x + (cell_width - thumbnail.width) // 2, y + 4))
            draw.text((x + 6, y + 153), f"Actual: {true_name[:27]}", fill="black")
            draw.text((x + 6, y + 170), f"Pred: {predicted_name[:27]}", fill="black")
            draw.text((x + 6, y + 187), f"Score: {confidence:.1%}", fill="black")
        sheet.save(args.output_dir / f"misclassified_contact_sheet_{page_number:02d}.jpg", quality=90)

    correct = sum(row["correct"] for row in output_rows)
    print(f"Test images reviewed: {len(output_rows)}")
    print(f"Correct: {correct} | Misclassified: {len(review_items)}")
    print(f"Prediction CSV: {report_path}")
    print(f"Contact sheets: {args.output_dir}/misclassified_contact_sheet_*.jpg")


if __name__ == "__main__":
    main()
