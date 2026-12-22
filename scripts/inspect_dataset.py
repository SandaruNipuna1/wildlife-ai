"""Inspect an ImageFolder-style wildlife dataset and write an audit report.

Expected layout:
    data/raw/<class_name>/<image files>

This script does not move, rename, or modify source images.
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from PIL import Image, UnidentifiedImageError

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}


def inspect_dataset(root: Path) -> dict:
    if not root.exists() or not root.is_dir():
        raise FileNotFoundError(f"Dataset directory does not exist: {root}")

    classes: dict[str, int] = {}
    dimensions: Counter[str] = Counter()
    corrupt: list[str] = []
    total_images = 0

    class_dirs = sorted(path for path in root.iterdir() if path.is_dir())
    for class_dir in class_dirs:
        count = 0
        for image_path in sorted(class_dir.rglob("*")):
            if not image_path.is_file() or image_path.suffix.lower() not in IMAGE_EXTENSIONS:
                continue
            total_images += 1
            try:
                with Image.open(image_path) as image:
                    image.verify()
                with Image.open(image_path) as image:
                    dimensions[f"{image.width}x{image.height}"] += 1
                count += 1
            except (UnidentifiedImageError, OSError, ValueError):
                corrupt.append(str(image_path))
        classes[class_dir.name] = count

    return {
        "dataset_root": str(root),
        "class_count": len(classes),
        "image_count": total_images,
        "valid_image_count": total_images - len(corrupt),
        "corrupt_image_count": len(corrupt),
        "classes": classes,
        "image_dimensions": dict(dimensions.most_common()),
        "corrupt_files": corrupt,
    }


def write_report(report: dict, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "dataset_report.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )

    with (output_dir / "class_counts.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["class_name", "image_count"])
        writer.writerows(sorted(report["classes"].items()))

    with (output_dir / "corrupt_files.txt").open("w", encoding="utf-8") as file:
        file.write("\n".join(report["corrupt_files"]))


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit an ImageFolder wildlife dataset.")
    parser.add_argument("--data-dir", type=Path, default=Path("data/raw"))
    parser.add_argument("--output-dir", type=Path, default=Path("reports/data_audit"))
    args = parser.parse_args()

    report = inspect_dataset(args.data_dir)
    write_report(report, args.output_dir)

    print(f"Classes: {report['class_count']}")
    print(f"Images found: {report['image_count']}")
    print(f"Valid images: {report['valid_image_count']}")
    print(f"Corrupt images: {report['corrupt_image_count']}")
    print(f"Reports written to: {args.output_dir}")


if __name__ == "__main__":
    main()
