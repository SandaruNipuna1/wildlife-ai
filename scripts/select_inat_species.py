"""Select a taxonomically balanced animal shortlist from iNaturalist 2021 Mini."""
from __future__ import annotations

import argparse
import csv
import json
import tarfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

NON_ANIMAL_SUPERCATEGORIES = {"plantae", "fungi"}
GROUP_TARGETS = {
    "Mammals": 8,
    "Birds": 7,
    "Reptiles": 5,
    "Amphibians": 3,
    "Ray-finned fishes": 4,
}
INVERTEBRATE_GROUPS = {"Animalia", "Insects", "Arachnids", "Mollusks"}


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
    """Count annotated images across animal supercategories, excluding plants and fungi."""
    categories = {}
    for item in dataset.get("categories", []):
        supercategory = str(item.get("supercategory", "")).strip()
        if supercategory.casefold() in NON_ANIMAL_SUPERCATEGORIES:
            continue
        categories[int(item["id"])] = item

    counts: Counter[int] = Counter()
    for annotation in dataset.get("annotations", []):
        category_id = int(annotation["category_id"])
        if category_id in categories:
            counts[category_id] += 1

    rows = []
    for category_id, category in categories.items():
        if counts[category_id] == 0:
            continue
        rows.append({
            "category_id": category_id,
            "species_name": str(category.get("name", "")).strip(),
            "supercategory": str(category.get("supercategory", "")).strip(),
            "image_count": counts[category_id],
        })
    return sorted(rows, key=lambda row: (
        row["supercategory"].casefold(), -row["image_count"], row["species_name"].casefold()
    ))


def select_balanced_species(rows: list[dict[str, Any]], limit: int = 30) -> list[dict[str, Any]]:
    """Apply transparent group targets; fill any unavailable slots from remaining groups."""
    if limit < 1:
        raise ValueError("limit must be at least 1.")
    buckets: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        buckets[row["supercategory"]].append(row)
    for group in buckets:
        buckets[group].sort(key=lambda row: (row["species_name"].casefold(), row["category_id"]))

    targets = dict(GROUP_TARGETS)
    if limit != 30:
        # Scale the intended 30-class mix proportionally for previews and tests.
        targets = {key: round(value * limit / 30) for key, value in GROUP_TARGETS.items()}
    targets["Invertebrates"] = max(0, limit - sum(targets.values()))

    selected: list[dict[str, Any]] = []
    used_ids: set[int] = set()
    for group, target in targets.items():
        # Supercategory labels in the annotation file use title case; normalize
        # them so that the published targets match the source metadata.
        normalized = {key.casefold(): key for key in buckets}
        if group == "Ray-finned fishes":
            source_groups = [normalized.get("ray-finned fishes", group)]
        elif group == "Invertebrates":
            source_groups = [normalized[key.casefold()] for key in sorted(INVERTEBRATE_GROUPS) if key.casefold() in normalized]
        else:
            source_groups = [normalized.get(group.casefold(), group)]
        candidates = [row for source in source_groups for row in buckets.get(source, [])]
        for row in candidates:
            if len([r for r in selected if r.get("selection_group") == group]) >= target:
                break
            if row["category_id"] not in used_ids:
                selected.append({**row, "selection_group": group})
                used_ids.add(row["category_id"])

    if len(selected) < limit:
        remaining = [row for row in rows if row["category_id"] not in used_ids]
        for row in remaining:
            selected.append({**row, "selection_group": "Additional animal"})
            if len(selected) == limit:
                break
    return selected[:limit]


def write_species_candidates(rows: list[dict[str, Any]], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fields = ["category_id", "species_name", "supercategory", "selection_group", "image_count"]
    with output_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Select a balanced 30-species animal shortlist from iNaturalist 2021 Mini."
    )
    parser.add_argument("--annotations", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("data/metadata/initial_30_species.csv"))
    parser.add_argument("--limit", type=int, default=30)
    args = parser.parse_args()

    dataset = load_inat_json(args.annotations)
    candidates = rank_animal_species(dataset)
    selected = select_balanced_species(candidates, args.limit)
    write_species_candidates(selected, args.output)

    by_group = Counter(row["supercategory"] for row in candidates)
    selected_groups = Counter(row["selection_group"] for row in selected)
    print(f"Animal species found: {len(candidates)}")
    print("Available species by dataset supercategory:")
    for group, count in sorted(by_group.items()):
        print(f"  {group}: {count}")
    print(f"Species selected: {len(selected)}")
    print("Selection targets:")
    for group, count in sorted(selected_groups.items()):
        print(f"  {group}: {count}")
    print(f"Candidate manifest: {args.output}")


if __name__ == "__main__":
    main()
