"""Stream iNaturalist 2021 Mini and save only images in an approved species CSV.

The source is one large gzip-compressed tar archive. Individual members cannot
be fetched independently from this format, so this script streams the archive
and stops once all requested images have been found. It does not save the
42 GB archive to disk, but it may transfer a substantial amount of data.
"""
from __future__ import annotations

import argparse
import csv
import re
import shutil
import tarfile
import urllib.request
from collections import Counter
from pathlib import Path, PurePosixPath
from typing import Any

from PIL import Image, UnidentifiedImageError

from scripts.select_inat_species import load_inat_json

DEFAULT_ARCHIVE_URL = (
    "https://ml-inat-competition-datasets.s3.amazonaws.com/2021/train_mini.tar.gz"
)
DEFAULT_ANNOTATIONS = Path("data/external/train_mini.json.tar.gz")
DEFAULT_SPECIES_CSV = Path("data/metadata/initial_30_species.csv")
DEFAULT_OUTPUT = Path("data/raw")
DEFAULT_METADATA = Path("data/metadata/acquired_images.csv")


def _safe_class_dir(species_name: str) -> str:
    """Convert a scientific name into a safe, readable folder name."""
    cleaned = re.sub(r"[^A-Za-z0-9._ -]+", "", species_name).strip()
    cleaned = re.sub(r"\\s+", "_", cleaned)
    if not cleaned or cleaned in {".", ".."}:
        raise ValueError(f"Unsafe or empty species name: {species_name!r}")
    return cleaned


def load_selected_species(csv_path: Path) -> dict[int, dict[str, Any]]:
    """Read the approved species CSV keyed by iNaturalist category ID."""
    selected: dict[int, dict[str, Any]] = {}
    with csv_path.open("r", newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        required = {"category_id", "species_name"}
        if not reader.fieldnames or not required.issubset(reader.fieldnames):
            raise ValueError(f"{csv_path} must contain columns: {sorted(required)}")
        for row in reader:
            category_id = int(row["category_id"])
            if category_id in selected:
                raise ValueError(f"Duplicate category_id in species CSV: {category_id}")
            selected[category_id] = {
                "category_id": category_id,
                "species_name": row["species_name"].strip(),
                "class_dir": _safe_class_dir(row["species_name"]),
                "expected_count": int(row.get("image_count") or 0),
            }
    if not selected:
        raise ValueError(f"No species found in {csv_path}")
    return selected


def build_image_targets(
    annotation_data: dict[str, Any],
    selected: dict[int, dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    """Map selected image filename stems to image and attribution metadata."""
    selected_ids = set(selected)
    annotations_by_image: dict[int, int] = {}
    for annotation in annotation_data.get("annotations", []):
        image_id = int(annotation["image_id"])
        category_id = int(annotation["category_id"])
        if category_id in selected_ids:
            if image_id in annotations_by_image:
                raise ValueError(f"Multiple annotations found for image ID {image_id}")
            annotations_by_image[image_id] = category_id

    targets: dict[str, dict[str, Any]] = {}
    counts: Counter[int] = Counter()
    for image in annotation_data.get("images", []):
        image_id = int(image["id"])
        category_id = annotations_by_image.get(image_id)
        if category_id is None:
            continue
        file_name = str(image["file_name"])
        stem = PurePosixPath(file_name).stem
        if stem in targets:
            raise ValueError(f"Duplicate image filename stem in annotations: {stem}")
        species = selected[category_id]
        targets[stem] = {
            "image_id": image_id,
            "category_id": category_id,
            "species_name": species["species_name"],
            "class_dir": species["class_dir"],
            "file_name": file_name,
            "license_code": image.get("license", ""),
            "rights_holder": image.get("rights_holder", ""),
            "observation_date": image.get("date", ""),
        }
        counts[category_id] += 1

    missing_categories = selected_ids - set(counts)
    if missing_categories:
        raise ValueError(
            "No annotated images found for selected category IDs: "
            + ", ".join(map(str, sorted(missing_categories)))
        )

    for category_id, species in selected.items():
        expected = species["expected_count"]
        actual = counts[category_id]
        if expected and actual != expected:
            raise ValueError(
                f"{species['species_name']}: CSV says {expected} images, "
                f"but annotations contain {actual}."
            )
    return targets


def _is_valid_image(path: Path) -> bool:
    try:
        with Image.open(path) as image:
            image.verify()
        return True
    except (UnidentifiedImageError, OSError, ValueError):
        return False


class _ProgressReader:
    """Count compressed bytes read from the streaming HTTP response."""

    def __init__(self, stream: Any, total_bytes: int | None):
        self.stream = stream
        self.total_bytes = total_bytes
        self.bytes_read = 0
        self.next_report = 256 * 1024 * 1024

    def read(self, size: int = -1) -> bytes:
        data = self.stream.read(size)
        self.bytes_read += len(data)
        if self.bytes_read >= self.next_report:
            if self.total_bytes:
                percent = self.bytes_read * 100 / self.total_bytes
                print(
                    f"Archive stream: {self.bytes_read / (1024 ** 3):.2f} GB "
                    f"({percent:.1f}%)"
                )
            else:
                print(f"Archive stream: {self.bytes_read / (1024 ** 3):.2f} GB")
            self.next_report = self.bytes_read + 256 * 1024 * 1024
        return data


def write_acquisition_metadata(rows: list[dict[str, Any]], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "image_id", "category_id", "species_name", "saved_path",
        "archive_file_name", "license_code", "rights_holder", "observation_date",
    ]
    with output_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def stream_selected_images(
    archive_stream: Any,
    targets: dict[str, dict[str, Any]],
    output_dir: Path,
) -> tuple[list[dict[str, Any]], set[str]]:
    """Read a tar.gz stream and write only matching image members."""
    output_dir.mkdir(parents=True, exist_ok=True)
    found: set[str] = set()
    metadata_rows: list[dict[str, Any]] = []

    with tarfile.open(fileobj=archive_stream, mode="r|gz") as archive:
        for member in archive:
            if not member.isfile():
                continue
            stem = PurePosixPath(member.name).stem
            target = targets.get(stem)
            if target is None or stem in found:
                continue

            destination_dir = output_dir / target["class_dir"]
            destination_dir.mkdir(parents=True, exist_ok=True)
            suffix = PurePosixPath(member.name).suffix.lower() or ".jpg"
            filename = f"{target['image_id']}_{stem}{suffix}"
            destination = destination_dir / filename
            temporary = destination.with_suffix(destination.suffix + ".part")

            source = archive.extractfile(member)
            if source is None:
                continue
            try:
                with source, temporary.open("wb") as output:
                    shutil.copyfileobj(source, output)
                if not _is_valid_image(temporary):
                    temporary.unlink(missing_ok=True)
                    print(f"Skipped unreadable image: {member.name}")
                    continue
                temporary.replace(destination)
            finally:
                if temporary.exists():
                    temporary.unlink()

            found.add(stem)
            metadata_rows.append({
                "image_id": target["image_id"],
                "category_id": target["category_id"],
                "species_name": target["species_name"],
                "saved_path": destination.as_posix(),
                "archive_file_name": target["file_name"],
                "license_code": target["license_code"],
                "rights_holder": target["rights_holder"],
                "observation_date": target["observation_date"],
            })

            if len(found) == len(targets):
                break

    return metadata_rows, found


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Selectively stream iNaturalist 2021 Mini images for approved species."
    )
    parser.add_argument("--annotations", type=Path, default=DEFAULT_ANNOTATIONS)
    parser.add_argument("--species-csv", type=Path, default=DEFAULT_SPECIES_CSV)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--metadata-output", type=Path, default=DEFAULT_METADATA)
    parser.add_argument("--archive-url", default=DEFAULT_ARCHIVE_URL)
    parser.add_argument(
        "--confirm-full-archive-download",
        action="store_true",
        help="Authorize streaming potentially tens of GB from the official archive.",
    )
    parser.add_argument(
        "--max-transfer-gb",
        type=float,
        default=45.0,
        help="Abort if the server advertises a larger archive (default: 45 GB).",
    )
    args = parser.parse_args()

    selected = load_selected_species(args.species_csv)
    annotation_data = load_inat_json(args.annotations)
    targets = build_image_targets(annotation_data, selected)

    expected = len(targets)
    print(f"Approved species: {len(selected)}")
    print(f"Images requested: {expected}")
    print(f"Output directory: {args.output_dir}")
    print("Only matching images will be saved; the compressed archive will not be stored.")

    if not args.confirm_full_archive_download:
        print("\nDRY RUN: no network request was made and no images were downloaded.")
        print(
            "Important: train_mini.tar.gz is a single gzip-compressed tar archive. "
            "Selective extraction still requires streaming through the archive, "
            "which may transfer up to approximately 42 GB."
        )
        print("Review the transfer cost, then rerun with --confirm-full-archive-download.")
        return

    request = urllib.request.Request(
        args.archive_url,
        headers={"User-Agent": "wildlife-ai-dataset-tool/1.0"},
    )
    with urllib.request.urlopen(request, timeout=90) as response:
        length_header = response.headers.get("Content-Length")
        total_bytes = int(length_header) if length_header else None
        if total_bytes is not None:
            total_gb = total_bytes / (1024 ** 3)
            print(f"Server archive size: {total_gb:.2f} GB")
            if total_gb > args.max_transfer_gb:
                raise RuntimeError(
                    f"Archive is {total_gb:.2f} GB, exceeding the configured "
                    f"{args.max_transfer_gb:.2f} GB transfer limit."
                )
        else:
            print("Server did not provide Content-Length; transfer size is unknown.")

        progress = _ProgressReader(response, total_bytes)
        metadata_rows, found = stream_selected_images(progress, targets, args.output_dir)

    write_acquisition_metadata(metadata_rows, args.metadata_output)
    missing = expected - len(found)
    print(f"Images saved and verified: {len(found)} / {expected}")
    print(f"Compressed bytes streamed: {progress.bytes_read / (1024 ** 3):.2f} GB")
    print(f"Image metadata written to: {args.metadata_output}")
    if missing:
        print(f"WARNING: {missing} requested images were not found or failed verification.")
        raise SystemExit(1)
    print("All requested images were found and passed basic image verification.")


if __name__ == "__main__":
    main()
