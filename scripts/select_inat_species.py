"""Select a taxonomically diverse animal shortlist from iNaturalist 2021 Mini."""
from __future__ import annotations

import argparse
import csv
import json
import tarfile
from collections import Counter
from pathlib import Path
from typing import Any

NON_ANIMAL_SUPERCATEGORIES = {"plantae", "fungi"}
EXCLUDED_COMMON_NAME_TERMS = {"mite", "tick"}
VERTEBRATE_CLASSES = {
    "mammalia", "aves", "reptilia", "amphibia", "actinopterygii",
    "chondrichthyes", "mammal", "bird", "reptile", "amphibian",
}
GROUP_TARGETS = {
    "Mammals": 8,
    "Birds": 7,
    "Reptiles": 5,
    "Amphibians": 3,
    "Fishes": 4,
    "Invertebrates": 3,
}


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


def _field(category: dict[str, Any], *names: str) -> str:
    for name in names:
        value = category.get(name)
        if value is not None and str(value).strip():
            return str(value).strip()
    return ""


def _selection_group(category: dict[str, Any]) -> str | None:
    """Use taxonomic class where available; supercategory is a safe fallback."""
    supercategory = _field(category, "supercategory").casefold()
    taxon_class = _field(category, "class", "class_name", "taxon_class_name").casefold()

    if supercategory == "mammals" or taxon_class in {"mammalia", "mammal"}:
        return "Mammals"
    if supercategory == "birds" or taxon_class in {"aves", "bird"}:
        return "Birds"
    if supercategory == "reptiles" or taxon_class in {"reptilia", "reptile"}:
        return "Reptiles"
    if supercategory == "amphibians" or taxon_class in {"amphibia", "amphibian"}:
        return "Amphibians"
    if supercategory == "ray-finned fishes" or taxon_class in {
        "actinopterygii", "chondrichthyes", "myxini", "petromyzontida",
        "cephalaspidomorphi", "fish", "fishes",
    }:
        return "Fishes"
    if supercategory in {"insects", "arachnids", "mollusks"}:
        return "Invertebrates"

    # "Animalia" is a catch-all, not an invertebrate taxon. Only classify it
    # as an invertebrate when the category provides a non-vertebrate class.
    if supercategory == "animalia" and taxon_class:
        if taxon_class not in VERTEBRATE_CLASSES:
            return "Invertebrates"
    return None


def _diversity_group(category: dict[str, Any], selection_group: str) -> str:
    """Return a broad subgroup used to diversify fish and invertebrate picks."""
    supercategory = _field(category, "supercategory").casefold()
    taxon_class = _field(category, "class", "class_name", "taxon_class_name")
    class_key = taxon_class.casefold()

    if selection_group == "Fishes":
        if class_key == "chondrichthyes":
            return "Cartilaginous fishes"
        if class_key == "actinopterygii" or supercategory == "ray-finned fishes":
            return "Ray-finned fishes"
        if class_key in {"myxini", "petromyzontida", "cephalaspidomorphi"}:
            return "Jawless fishes"
        return taxon_class or "Other fishes"

    if selection_group == "Invertebrates":
        if supercategory == "insects":
            return "Insects"
        if supercategory == "arachnids":
            return "Arachnids"
        if supercategory == "mollusks":
            return "Mollusks"
        return "Other invertebrates"

    return selection_group


def rank_animal_species(dataset: dict[str, Any]) -> list[dict[str, Any]]:
    """Count annotations and retain suitable animal categories."""
    categories: dict[int, dict[str, Any]] = {}
    for category in dataset.get("categories", []):
        supercategory = _field(category, "supercategory").casefold()
        if supercategory in NON_ANIMAL_SUPERCATEGORIES:
            continue
        common_name = _field(category, "common_name", "commonName").casefold()
        if any(term in common_name for term in EXCLUDED_COMMON_NAME_TERMS):
            continue
        if _selection_group(category) is None:
            continue
        categories[int(category["id"])] = category

    counts: Counter[int] = Counter()
    for annotation in dataset.get("annotations", []):
        category_id = int(annotation["category_id"])
        if category_id in categories:
            counts[category_id] += 1

    rows = []
    for category_id, category in categories.items():
        if counts[category_id] == 0:
            continue
        group = _selection_group(category) or ""
        rows.append({
            "category_id": category_id,
            "species_name": _field(category, "name"),
            "common_name": _field(category, "common_name", "commonName"),
            "supercategory": _field(category, "supercategory"),
            "class_name": _field(category, "class", "class_name", "taxon_class_name"),
            "order_name": _field(category, "order", "order_name", "taxon_order_name"),
            "family_name": _field(category, "family", "family_name", "taxon_family_name"),
            "selection_group": group,
            "diversity_group": _diversity_group(category, group),
            "image_count": counts[category_id],
        })
    return sorted(rows, key=lambda row: (
        row["selection_group"], row["diversity_group"],
        row["family_name"], row["species_name"].casefold()
    ))


def _diverse_pick(
    candidates: list[dict[str, Any]],
    target: int,
    already_selected: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Prefer new families and orders, including those not yet represented."""
    remaining = list(candidates)
    chosen: list[dict[str, Any]] = []
    used_families = {
        row["family_name"].casefold()
        for row in (already_selected or []) if row["family_name"]
    }
    used_orders = {
        row["order_name"].casefold()
        for row in (already_selected or []) if row["order_name"]
    }

    while remaining and len(chosen) < target:
        def score(row: dict[str, Any]) -> tuple[int, int, int, str]:
            family = row["family_name"].casefold()
            order = row["order_name"].casefold()
            return (
                0 if family and family not in used_families else 1,
                0 if order and order not in used_orders else 1,
                0 if row["common_name"] else 1,
                row["species_name"].casefold(),
            )
        remaining.sort(key=score)
        row = remaining.pop(0)
        chosen.append(row)
        if row["family_name"]:
            used_families.add(row["family_name"].casefold())
        if row["order_name"]:
            used_orders.add(row["order_name"].casefold())
    return chosen


def _diverse_pick_by_subgroup(
    candidates: list[dict[str, Any]], target: int
) -> list[dict[str, Any]]:
    """Cover available broad subgroups, then maximize family/order diversity."""
    if target <= 0 or not candidates:
        return []

    chosen: list[dict[str, Any]] = []
    used_ids: set[int] = set()
    subgroup_names = sorted({row["diversity_group"] for row in candidates})

    # First pass: one species from each available subgroup, as capacity allows.
    for subgroup in subgroup_names:
        if len(chosen) >= target:
            break
        subgroup_rows = [
            row for row in candidates
            if row["diversity_group"] == subgroup and row["category_id"] not in used_ids
        ]
        picked = _diverse_pick(subgroup_rows, 1, already_selected=chosen)
        if picked:
            chosen.extend(picked)
            used_ids.add(picked[0]["category_id"])

    # Seed family/order tracking with the first-pass picks. This prevents
    # selecting a second species from a family already represented.
    if len(chosen) < target:
        remaining = [row for row in candidates if row["category_id"] not in used_ids]
        chosen.extend(_diverse_pick(
            remaining, target - len(chosen), already_selected=chosen
        ))
    return chosen


def select_balanced_species(rows: list[dict[str, Any]], limit: int = 30) -> list[dict[str, Any]]:
    """Select group targets while maximizing subgroup, order, and family diversity."""
    if limit < 1:
        raise ValueError("limit must be at least 1.")
    targets = dict(GROUP_TARGETS)
    if limit != 30:
        targets = {key: round(value * limit / 30) for key, value in GROUP_TARGETS.items()}
        difference = limit - sum(targets.values())
        targets["Invertebrates"] += difference

    selected: list[dict[str, Any]] = []
    used_ids: set[int] = set()
    for group, target in targets.items():
        candidates = [
            row for row in rows
            if row["selection_group"] == group and row["category_id"] not in used_ids
        ]
        if group in {"Fishes", "Invertebrates"}:
            picked = _diverse_pick_by_subgroup(candidates, target)
        else:
            picked = _diverse_pick(candidates, target)
        selected.extend(picked)
        used_ids.update(row["category_id"] for row in picked)

    # If the source lacks enough classes in a target group, fill remaining
    # places from any other supported animal group without duplicates.
    if len(selected) < limit:
        remaining = [row for row in rows if row["category_id"] not in used_ids]
        for row in _diverse_pick(remaining, limit - len(selected), already_selected=selected):
            selected.append(row)
            used_ids.add(row["category_id"])

    return selected[:limit]



def select_reserve_species(
    rows: list[dict[str, Any]],
    selected: list[dict[str, Any]],
    per_group: int = 5,
) -> list[dict[str, Any]]:
    """Return popular, unselected species as a same-group reserve pool.

    Annotation counts are only a shortlist signal; Open Data availability and
    photo licences must still be checked by the API acquisition pipeline.
    """
    if per_group < 0:
        raise ValueError("per_group cannot be negative.")
    selected_ids = {row["category_id"] for row in selected}
    reserves = []
    for group in GROUP_TARGETS:
        candidates = [
            row for row in rows
            if row["selection_group"] == group
            and row["category_id"] not in selected_ids
        ]
        candidates.sort(key=lambda row: (
            -int(row.get("image_count", 0)),
            row.get("family_name", "").casefold(),
            row.get("species_name", "").casefold(),
        ))
        reserves.extend(candidates[:per_group])
    return reserves


def write_species_candidates(rows: list[dict[str, Any]], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "category_id", "species_name", "common_name", "supercategory",
        "class_name", "order_name", "family_name", "selection_group",
        "diversity_group", "image_count",
    ]
    with output_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Select a taxonomically diverse 30-species animal shortlist from iNaturalist 2021 Mini."
    )
    parser.add_argument("--annotations", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("data/metadata/initial_30_species.csv"))
    parser.add_argument("--limit", type=int, default=30)
    parser.add_argument(
        "--alternates-output", type=Path, default=None,
        help="Optionally write a same-group reserve species list for acquisition testing.",
    )
    parser.add_argument(
        "--alternates-per-group", type=int, default=5,
        help="Maximum reserve species per animal group (default: 5).",
    )
    args = parser.parse_args()

    dataset = load_inat_json(args.annotations)
    candidates = rank_animal_species(dataset)
    selected = select_balanced_species(candidates, args.limit)
    write_species_candidates(selected, args.output)
    if args.alternates_output:
        reserves = select_reserve_species(
            candidates, selected, per_group=args.alternates_per_group
        )
        write_species_candidates(reserves, args.alternates_output)
        reserve_counts = Counter(row["selection_group"] for row in reserves)
        print(f"Reserve species written to: {args.alternates_output}")
        print("Reserve species by group:")
        for group, count in sorted(reserve_counts.items()):
            print(f"  {group}: {count}")

    available = Counter(row["selection_group"] for row in candidates)
    chosen = Counter(row["selection_group"] for row in selected)
    print(f"Eligible animal species found: {len(candidates)}")
    print("Available species by group:")
    for group, count in sorted(available.items()):
        print(f"  {group}: {count}")
    print(f"Species selected: {len(selected)}")
    print("Selected species by group:")
    for group, count in sorted(chosen.items()):
        print(f"  {group}: {count}")
    print("Selected fish and invertebrate subgroups:")
    subgroup_counts = Counter(
        row["diversity_group"] for row in selected
        if row["selection_group"] in {"Fishes", "Invertebrates"}
    )
    for subgroup, count in sorted(subgroup_counts.items()):
        print(f"  {subgroup}: {count}")
    missing_taxonomy = sum(not row["family_name"] or not row["order_name"] for row in selected)
    if missing_taxonomy:
        print(f"Note: {missing_taxonomy} selected rows lack order/family metadata; review them manually.")
    print(f"Manifest written to: {args.output}")


if __name__ == "__main__":
    main()
