"""Rank animal species in iNaturalist 2021 Mini metadata without downloading images."""
from __future__ import annotations

import argparse
import csv
import json
import tarfile
from collections import Counter
from pathlib import Path
from typing import Any


def load_inat_json(path: Path) -> dict[str, Any]:
    """Load JSON directly or from a single JSON member in a .tar.gz archive."""
    if path.name.endswith((".tar.gz", ".tgz")):
        with tarfile.open(path, "r:gz") as archive:
            members = [m for m in archive.getmembers() if m.isfile() and m.name.endswith(".json")]
            if len(members) != 1:
                raise ValueError(f"Expected exactly one JSON file in {path}; found {len(members)}.")
            stream = archive.extractfile(members[0])
            if stream is None:
                raise ValueError(f"Could not read JSON member in {path}.")
            return json.load(stream)
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def rank_animal_species(dataset: dict[str, Any]) -> list[dict[str, Any]]:
    """Count annotated images per species, excluding non-Animalia categories."""
    categories = {
        int(item["id"]): item
        for item in dataset.get("categories", [])
        if str(item.get("supercategory", "")).strip().casefold() == "animalia"
    }
    counts: Counter[int] = Counter()
    for annotation in dataset.get("annotations", []):
        category_id = int(annotation["category_id"])
        if category_id in categories:
            counts[category_id] += 1
    rows = [{
        "category_id": category_id,
        "species_name": str(category.get("name", "")).strip(),
        "supercategory": str(category.get("supercategory", "")).strip(),
        "image_count": counts[category_id],
    } for category_id, category in categories.items()]
    return sorted(rows, key=lambda row: (-row["image_count"], row["species_name"].casefold()))


def write_species_candidates(rows: list[dict[str, Any]], output_path: Path, limit: int = 30) -> list[dict[str, Any]]:
    if limit < 1:
        raise ValueError("limit must be at least 1.")
    selected = [row for row in rows if row["image_count"] > 0][:limit]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fields = ["category_id", "species_name", "supercategory", "image_count"]
    with output_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(selected)
    return selected


def main() -> None:
    parser = argparse.ArgumentParser(description="Rank Animalia species from iNaturalist 2021 Mini annotations.")
    parser.add_argument("--annotations", type=Path, required=True, help="Path to train_mini.json or train_mini.json.tar.gz.")
    parser.add_argument("--output", type=Path, default=Path("data/metadata/initial_30_species.csv"))
    parser.add_argument("--limit", type=int, default=30)
    args = parser.parse_args()
    dataset = load_inat_json(args.annotations)
    candidates = rank_animal_species(dataset)
    selected = write_species_candidates(candidates, args.output, args.limit)
    print(f"Animal species found: {len(candidates)}")
    print(f"Species written: {len(selected)}")
    print(f"Candidate manifest: {args.output}")
    if len(selected) < args.limit:
        print("Warning: fewer eligible species than requested.")


if __name__ == "__main__":
    main()
