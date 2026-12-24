"""Create and apply a human-reviewed image curation manifest.

Workflow:
  python -m scripts.curate_dataset init
  # Edit reports/curation/image_review.csv: pending -> keep/exclude/uncertain
  python -m scripts.curate_dataset apply
"""
from __future__ import annotations

import argparse
import csv
from collections import Counter
from pathlib import Path

DEFAULT_CLASSES = [
    "Ameiurus_melas",
    "Amia_calva",
    "Acanthisitta_chloris",
    "Acanthiza_chrysorrhoa",
]
FIELDS = ["image_path", "class_name", "split", "status", "notes"]
VALID_STATUSES = {"pending", "keep", "exclude", "uncertain"}


def read_csv(path: Path):
    with path.open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def write_csv(rows, path: Path, fields=FIELDS):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def initialise_review(split_manifest: Path, review_path: Path, class_names: list[str]):
    split_rows = read_csv(split_manifest)
    existing = {}
    if review_path.exists():
        existing = {
            row["image_path"]: row
            for row in read_csv(review_path)
        }

    rows = []
    for source in split_rows:
        if source["class_name"] not in class_names:
            continue
        previous = existing.get(source["image_path"], {})
        status = previous.get("status", "pending") or "pending"
        if status not in VALID_STATUSES:
            raise ValueError(f"Invalid saved review status {status!r} for {source['image_path']}")
        rows.append({
            "image_path": source["image_path"],
            "class_name": source["class_name"],
            "split": source["split"],
            "status": status,
            "notes": previous.get("notes", ""),
        })

    write_csv(rows, review_path)
    return rows


def apply_review(split_manifest: Path, review_path: Path, output_manifest: Path):
    split_rows = read_csv(split_manifest)
    review_rows = read_csv(review_path)
    review_by_path = {}
    for row in review_rows:
        path = row["image_path"]
        if path in review_by_path:
            raise ValueError(f"Duplicate image in review CSV: {path}")
        if row["status"] not in VALID_STATUSES:
            raise ValueError(f"Invalid review status {row['status']!r} for {path}")
        review_by_path[path] = row

    target_classes = {row["class_name"] for row in review_rows}
    source_target_paths = {
        row["image_path"] for row in split_rows
        if row["class_name"] in target_classes
    }
    if source_target_paths != set(review_by_path):
        missing = sorted(source_target_paths - set(review_by_path))
        extra = sorted(set(review_by_path) - source_target_paths)
        raise ValueError(f"Review CSV does not match source split manifest. Missing={missing[:5]}, extra={extra[:5]}")

    pending = [row["image_path"] for row in review_rows if row["status"] == "pending"]
    if pending:
        raise ValueError(
            f"{len(pending)} target images are still pending review. "
            "Mark every target image keep, exclude, or uncertain before applying."
        )

    curated = []
    excluded = Counter()
    kept = Counter()
    for row in split_rows:
        if row["class_name"] in target_classes:
            decision = review_by_path[row["image_path"]]["status"]
            if decision != "keep":
                excluded[(row["class_name"], decision)] += 1
                continue
            kept[row["class_name"]] += 1
        curated.append({key: row[key] for key in ("image_path", "class_name", "split")})

    remaining_classes = {row["class_name"] for row in curated}
    missing_classes = sorted(target_classes - remaining_classes)
    if missing_classes:
        raise ValueError(f"Curation removed every image for these classes: {missing_classes}")
    for class_name in target_classes:
        for split in ("train", "val", "test"):
            if not any(row["class_name"] == class_name and row["split"] == split for row in curated):
                raise ValueError(
                    f"Curation left {class_name} with no {split} images. "
                    "Keep at least one image per split or revise the review decisions."
                )

    write_csv(curated, output_manifest, fields=["image_path", "class_name", "split"])
    return curated, kept, excluded


def main():
    parser = argparse.ArgumentParser(description="Review and curate selected wildlife training images.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="Create or refresh the review CSV.")
    init_parser.add_argument("--manifest", type=Path, default=Path("data/processed/splits.csv"))
    init_parser.add_argument("--review", type=Path, default=Path("reports/curation/image_review.csv"))
    init_parser.add_argument("--classes", nargs="+", default=DEFAULT_CLASSES)

    apply_parser = subparsers.add_parser("apply", help="Create a new split manifest using review decisions.")
    apply_parser.add_argument("--manifest", type=Path, default=Path("data/processed/splits.csv"))
    apply_parser.add_argument("--review", type=Path, default=Path("reports/curation/image_review.csv"))
    apply_parser.add_argument("--output", type=Path, default=Path("data/processed/splits_curated.csv"))

    args = parser.parse_args()
    if args.command == "init":
        rows = initialise_review(args.manifest, args.review, args.classes)
        counts = Counter(row["class_name"] for row in rows)
        print(f"Review rows: {len(rows)}")
        for name, count in sorted(counts.items()):
            print(f"{name}: {count}")
        print(f"Review CSV: {args.review}")
        print("Edit status values to keep, exclude, or uncertain. Add notes when useful.")
    else:
        rows, kept, excluded = apply_review(args.manifest, args.review, args.output)
        print(f"Curated images retained: {len(rows)}")
        print(f"Curated split manifest: {args.output}")
        print("Retained target images:", dict(kept))
        print("Excluded target images by class/status:", dict(excluded))


if __name__ == "__main__":
    main()
