"""Build the reviewed 30-class, 1,500-photo iNaturalist manifest.

This combines complete original classes with five reviewed reserve species.
It creates metadata files only; it does not download images.
"""
from __future__ import annotations

import argparse
import csv
from collections import Counter
from pathlib import Path

ORIGINAL_SPECIES = Path("data/metadata/initial_30_species.csv")
ORIGINAL_MANIFEST = Path("data/metadata/inat_api_manifest.csv")
RESERVE_SPECIES = Path("data/metadata/reserve_species.csv")
RESERVE_MANIFEST = Path("data/metadata/reserve_inat_api_manifest.csv")
FINAL_SPECIES = Path("data/metadata/final_30_species.csv")
FINAL_MANIFEST = Path("data/metadata/final_inat_api_manifest.csv")
TARGET_PER_SPECIES = 50

# Replacements preserve the original 8/7/5/3/4/3 animal-group balance.
REPLACEMENTS = {
    "Acinonyx jubatus": "Antilocapra americana",          # Cheetah -> Pronghorn
    "Ceratotherium simum": "Balaenoptera acutorostrata",  # White rhino -> Minke whale
    "Acanthis cabaret": "Acanthisitta chloris",           # Lesser redpoll -> Rifleman
    "Accipiter badius": "Acanthiza chrysorrhoa",          # Shikra -> Yellow-rumped thornbill
    "Abaeis nicippe": "Acanalonia bivittata",             # Sleepy orange -> Two-striped planthopper
}
MANIFEST_FIELDS = [
    "category_id", "species_name", "common_name", "photo_id",
    "observation_id", "observation_url", "image_url", "license_code",
    "attribution", "observer_login", "observed_on",
]
EXPECTED_GROUPS = {
    "Mammals": 8, "Birds": 7, "Reptiles": 5,
    "Amphibians": 3, "Fishes": 4, "Invertebrates": 3,
}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def write_csv(rows: list[dict[str, str]], path: Path, fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def build_final_manifests(
    original_species: list[dict[str, str]],
    original_manifest: list[dict[str, str]],
    reserve_species: list[dict[str, str]],
    reserve_manifest: list[dict[str, str]],
    target_per_species: int = TARGET_PER_SPECIES,
) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    original_by_name = {row["species_name"]: row for row in original_species}
    reserve_by_name = {row["species_name"]: row for row in reserve_species}
    if len(original_by_name) != len(original_species):
        raise ValueError("Original species CSV contains duplicate species.")
    if len(reserve_by_name) != len(reserve_species):
        raise ValueError("Reserve species CSV contains duplicate species.")
    if len(original_species) != 30:
        raise ValueError("Expected exactly 30 original species.")

    original_counts = Counter(row["species_name"] for row in original_manifest)
    reserve_counts = Counter(row["species_name"] for row in reserve_manifest)

    for old_name, new_name in REPLACEMENTS.items():
        if old_name not in original_by_name:
            raise ValueError("Replacement source not found: " + old_name)
        if new_name not in reserve_by_name:
            raise ValueError("Replacement species not found: " + new_name)
        if original_counts[old_name] >= target_per_species:
            raise ValueError("Replacement source is already complete: " + old_name)
        if reserve_counts[new_name] < target_per_species:
            raise ValueError(
                "Replacement does not have enough eligible photos: {} ({}/{})".format(
                    new_name, reserve_counts[new_name], target_per_species
                )
            )

    final_names = [
        row["species_name"] for row in original_species
        if row["species_name"] not in REPLACEMENTS
    ] + list(REPLACEMENTS.values())
    if len(final_names) != 30 or len(set(final_names)) != 30:
        raise ValueError("Final selection must contain exactly 30 unique species.")

    final_species = []
    for name in final_names:
        source = original_by_name.get(name) or reserve_by_name[name]
        row = dict(source)
        row["image_count"] = str(target_per_species)
        final_species.append(row)

    rows_by_species: dict[str, list[dict[str, str]]] = {}
    for row in original_manifest + reserve_manifest:
        rows_by_species.setdefault(row["species_name"], []).append(row)

    final_manifest = []
    for name in final_names:
        available = rows_by_species.get(name, [])
        if len(available) < target_per_species:
            raise ValueError(
                "Insufficient manifest rows for {}: {}/{}".format(
                    name, len(available), target_per_species
                )
            )
        final_manifest.extend(available[:target_per_species])

    if len(final_manifest) != 30 * target_per_species:
        raise ValueError("Final manifest must contain exactly 1,500 rows.")

    photo_ids = [row["photo_id"] for row in final_manifest]
    observation_ids = [row["observation_id"] for row in final_manifest]
    if len(set(photo_ids)) != len(photo_ids):
        raise ValueError("Duplicate photo IDs found in final manifest.")
    if len(set(observation_ids)) != len(observation_ids):
        raise ValueError("Duplicate observation IDs found in final manifest.")
    if any(row["license_code"].lower() not in {"cc0", "cc-by"} for row in final_manifest):
        raise ValueError("Final manifest contains a photo outside CC0 / CC BY.")

    group_counts = Counter(row.get("selection_group", "") for row in final_species)
    if group_counts != Counter(EXPECTED_GROUPS):
        raise ValueError("Animal group balance changed: {}".format(dict(group_counts)))

    species_counts = Counter(row["species_name"] for row in final_manifest)
    if any(species_counts[name] != target_per_species for name in final_names):
        raise ValueError("Every selected species must have exactly 50 manifest rows.")

    return final_species, final_manifest


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build the reviewed 30-species, 1,500-photo metadata manifest."
    )
    parser.add_argument("--original-species", type=Path, default=ORIGINAL_SPECIES)
    parser.add_argument("--original-manifest", type=Path, default=ORIGINAL_MANIFEST)
    parser.add_argument("--reserve-species", type=Path, default=RESERVE_SPECIES)
    parser.add_argument("--reserve-manifest", type=Path, default=RESERVE_MANIFEST)
    parser.add_argument("--species-output", type=Path, default=FINAL_SPECIES)
    parser.add_argument("--manifest-output", type=Path, default=FINAL_MANIFEST)
    args = parser.parse_args()

    final_species, final_manifest = build_final_manifests(
        read_csv(args.original_species), read_csv(args.original_manifest),
        read_csv(args.reserve_species), read_csv(args.reserve_manifest),
    )
    species_fields = list(final_species[0].keys())
    write_csv(final_species, args.species_output, species_fields)
    write_csv(final_manifest, args.manifest_output, MANIFEST_FIELDS)

    print("Final species: {}".format(len(final_species)))
    print("Final eligible photo candidates: {}".format(len(final_manifest)))
    print("Animal-group balance:")
    for group, count in Counter(row["selection_group"] for row in final_species).items():
        print("  {}: {}".format(group, count))
    print("Replacements:")
    for old_name, new_name in REPLACEMENTS.items():
        print("  {} -> {}".format(old_name, new_name))
    print("Species list: {}".format(args.species_output))
    print("Photo manifest: {}".format(args.manifest_output))
    print("Metadata-only: no image files were downloaded.")


if __name__ == "__main__":
    main()
