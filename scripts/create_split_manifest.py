"""Create reproducible train/validation/test CSV splits."""
from __future__ import annotations

import argparse
from pathlib import Path

from wildlife_ai.dataset import build_split_manifest, write_split_manifest


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a stratified image split manifest.")
    parser.add_argument("--data-dir", type=Path, default=Path("data/raw"))
    parser.add_argument("--output", type=Path, default=Path("data/processed/splits.csv"))
    parser.add_argument("--train", type=float, default=0.70)
    parser.add_argument("--val", type=float, default=0.15)
    parser.add_argument("--test", type=float, default=0.15)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    rows = build_split_manifest(
        args.data_dir, args.train, args.val, args.test, args.seed
    )
    write_split_manifest(rows, args.output)

    counts = {"train": 0, "val": 0, "test": 0}
    for row in rows:
        counts[row["split"]] += 1

    print(f"Images assigned: {len(rows)}")
    print(f"Train: {counts['train']} | Validation: {counts['val']} | Test: {counts['test']}")
    print(f"Manifest written to: {args.output}")


if __name__ == "__main__":
    main()
