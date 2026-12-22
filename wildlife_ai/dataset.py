"""Reproducible, stratified image dataset split manifests."""
from __future__ import annotations

import csv
import random
from pathlib import Path

from PIL import Image, UnidentifiedImageError

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}


def _is_readable_image(path: Path) -> bool:
    try:
        with Image.open(path) as image:
            image.verify()
        return True
    except (UnidentifiedImageError, OSError, ValueError):
        return False


def build_split_manifest(
    data_dir: Path,
    train_ratio: float = 0.70,
    val_ratio: float = 0.15,
    test_ratio: float = 0.15,
    seed: int = 42,
) -> list[dict[str, str]]:
    """Build a per-class split manifest without copying or modifying images."""
    ratios = (train_ratio, val_ratio, test_ratio)
    if any(ratio <= 0 for ratio in ratios):
        raise ValueError("All split ratios must be greater than zero.")
    if abs(sum(ratios) - 1.0) > 1e-8:
        raise ValueError("Train, validation, and test ratios must sum to 1.")

    if not data_dir.is_dir():
        raise FileNotFoundError(f"Dataset directory does not exist: {data_dir}")

    rng = random.Random(seed)
    rows: list[dict[str, str]] = []
    class_dirs = sorted(path for path in data_dir.iterdir() if path.is_dir())
    if not class_dirs:
        raise ValueError(f"No class directories found in {data_dir}")

    for class_dir in class_dirs:
        images = sorted(
            path for path in class_dir.rglob("*")
            if path.is_file()
            and path.suffix.lower() in IMAGE_EXTENSIONS
            and _is_readable_image(path)
        )
        if len(images) < 3:
            raise ValueError(
                f"Class '{class_dir.name}' has {len(images)} readable images; "
                "at least 3 are required for train/validation/test."
            )

        rng.shuffle(images)
        count = len(images)
        # Reserve at least one image for validation and test, even for tiny classes.
        train_end = max(1, min(count - 2, int(count * train_ratio)))
        val_end = max(
            train_end + 1,
            min(count - 1, int(count * (train_ratio + val_ratio))),
        )

        assignments = (
            [("train", path) for path in images[:train_end]]
            + [("val", path) for path in images[train_end:val_end]]
            + [("test", path) for path in images[val_end:]]
        )
        for split, path in assignments:
            rows.append({
                "image_path": path.relative_to(data_dir.parent).as_posix(),
                "class_name": class_dir.name,
                "split": split,
            })

    return sorted(rows, key=lambda row: (row["class_name"], row["split"], row["image_path"]))


def write_split_manifest(rows: list[dict[str, str]], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=["image_path", "class_name", "split"])
        writer.writeheader()
        writer.writerows(rows)
