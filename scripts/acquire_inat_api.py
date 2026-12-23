"""Acquire individually licensed iNaturalist Open Data photos.

Default mode prepares a metadata manifest only. Pass --download to fetch images.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
import http.client
import socket
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from PIL import Image, UnidentifiedImageError

DEFAULT_SPECIES_CSV = Path("data/metadata/initial_30_species.csv")
DEFAULT_MANIFEST = Path("data/metadata/inat_api_manifest.csv")
DEFAULT_OUTPUT = Path("data/raw")
DEFAULT_METADATA = Path("data/metadata/acquired_images.csv")
API_BASE = "https://api.inaturalist.org/v1"
OPEN_DATA_HOST = "inaturalist-open-data.s3.amazonaws.com"
ALLOWED_LICENSES = {"cc0", "cc-by"}
USER_AGENT = "wildlife-ai-student-project/1.0 (dataset acquisition; respectful low-rate requests)"
MANIFEST_FIELDS = [
    "category_id", "species_name", "common_name", "photo_id",
    "observation_id", "observation_url", "image_url", "license_code",
    "attribution", "observer_login", "observed_on",
]
OUTPUT_FIELDS = MANIFEST_FIELDS + ["saved_path"]


def safe_class_dir(species_name: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._ -]+", "", species_name).strip()
    cleaned = cleaned.replace(" ", "_")
    if not cleaned or cleaned in {".", ".."}:
        raise ValueError("Unsafe or empty species name: {!r}".format(species_name))
    return cleaned


def load_selected_species(csv_path: Path, images_per_species: int | None = None) -> list[dict[str, Any]]:
    selected = []
    with csv_path.open("r", newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        required = {"species_name", "image_count"}
        if not reader.fieldnames or not required.issubset(reader.fieldnames):
            raise ValueError("{} must contain columns {}".format(csv_path, sorted(required)))
        for row in reader:
            species_name = row["species_name"].strip()
            target = images_per_species if images_per_species is not None else int(row["image_count"] or 0)
            if not species_name or target < 1:
                raise ValueError("Each species needs a name and a positive image_count.")
            selected.append({
                "category_id": row.get("category_id", ""),
                "species_name": species_name,
                "common_name": row.get("common_name", ""),
                "class_dir": safe_class_dir(species_name),
                "target_count": target,
            })
    if not selected:
        raise ValueError("No species found in {}".format(csv_path))
    return selected


def api_get_json(endpoint: str, params: dict[str, Any], retries: int = 4) -> dict[str, Any]:
    query = urllib.parse.urlencode(params)
    request = urllib.request.Request(
        "{}/{}?{}".format(API_BASE, endpoint.lstrip("/"), query),
        headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
    )
    transient_errors = (
        urllib.error.URLError, TimeoutError, socket.timeout,
        ConnectionResetError, ConnectionAbortedError, BrokenPipeError,
        http.client.IncompleteRead, http.client.RemoteDisconnected,
    )
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            if error.code not in (429, 500, 502, 503, 504) or attempt == retries - 1:
                raise
            delay = min(45, 2 ** (attempt + 1))
            print("iNaturalist API returned HTTP {}; retrying in {}s".format(error.code, delay))
            time.sleep(delay)
        except transient_errors as error:
            if attempt == retries - 1:
                raise
            delay = min(45, 2 ** (attempt + 1))
            print("Temporary iNaturalist connection error ({}); retrying in {}s".format(
                error.__class__.__name__, delay
            ))
            time.sleep(delay)
    raise RuntimeError("iNaturalist API request failed after retries")


def resolve_taxon_id(species_name: str) -> int:
    """Resolve exact scientific names, including taxa that autocomplete omits."""
    candidates: dict[int, dict[str, Any]] = {}

    # Autocomplete is fast, but can omit taxa whose names are inactive or synonyms.
    for active in ("true", "false"):
        payload = api_get_json("taxa/autocomplete", {
            "q": species_name, "per_page": 30, "is_active": active,
        })
        for item in payload.get("results", []):
            if item.get("name", "").casefold() == species_name.casefold():
                candidates[int(item["id"])] = item

    # The broader taxa search is a fallback for older names and autocomplete gaps.
    if not candidates:
        for active in ("true", "false"):
            payload = api_get_json("taxa", {
                "q": species_name, "rank": "species", "per_page": 30,
                "is_active": active,
            })
            for item in payload.get("results", []):
                names = {item.get("name", "").casefold()}
                for taxon_name in item.get("taxon_names", []):
                    if taxon_name.get("is_valid", True):
                        names.add((taxon_name.get("name") or "").casefold())
                if species_name.casefold() in names and item.get("rank") == "species":
                    candidates[int(item["id"])] = item

    if not candidates:
        raise ValueError(
            "Could not resolve {!r} through iNaturalist active or inactive species taxa. "
            "Check whether the selected name is an obsolete taxon or synonym; synonyms need manual review before substitution.".format(species_name)
        )

    # Prefer an active exact scientific-name match; otherwise use the exact inactive taxon.
    active_exact = [
        item for item in candidates.values()
        if item.get("name", "").casefold() == species_name.casefold()
        and item.get("is_active", True)
    ]
    exact = active_exact or [
        item for item in candidates.values()
        if item.get("name", "").casefold() == species_name.casefold()
    ]
    if exact:
        return int(exact[0]["id"])
    raise ValueError("No unambiguous exact species taxon found for {!r}".format(species_name))


def medium_open_data_url(photo: dict[str, Any]) -> str | None:
    """Return a medium-size URL only for photos hosted in the open-data bucket."""
    url = photo.get("url") or ""
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname != OPEN_DATA_HOST:
        return None
    match = re.search(r"/(square|thumb|small|medium|large|original)\.([A-Za-z0-9]+)$", parsed.path)
    if not match:
        return None
    extension = match.group(2).lower()
    if extension not in {"jpg", "jpeg", "png"}:
        return None
    return parsed._replace(path=parsed.path[:match.start()] + "/medium." + extension).geturl()


def extract_observation_candidates(
    observations: list[dict[str, Any]],
    species: dict[str, Any],
    seen_photo_ids: set[int],
    seen_observation_ids: set[int],
) -> list[dict[str, Any]]:
    """Choose at most one eligible image per observation."""
    candidates = []
    for observation in observations:
        observation_id = int(observation.get("id", 0))
        taxon = observation.get("taxon") or {}
        if not observation_id or observation_id in seen_observation_ids:
            continue
        if taxon.get("name", "").casefold() != species["species_name"].casefold():
            continue
        chosen = None
        for photo in observation.get("photos") or []:
            photo_id = int(photo.get("id", 0))
            license_code = (photo.get("license_code") or "").lower()
            image_url = medium_open_data_url(photo)
            if (
                photo_id and photo_id not in seen_photo_ids
                and license_code in ALLOWED_LICENSES and image_url
            ):
                chosen = (photo, photo_id, license_code, image_url)
                break
        if chosen is None:
            continue
        photo, photo_id, license_code, image_url = chosen
        user = observation.get("user") or {}
        candidates.append({
            "category_id": species["category_id"],
            "species_name": species["species_name"],
            "common_name": species["common_name"],
            "photo_id": photo_id,
            "observation_id": observation_id,
            "observation_url": observation.get("uri") or "https://www.inaturalist.org/observations/{}".format(observation_id),
            "image_url": image_url,
            "license_code": license_code,
            "attribution": photo.get("attribution") or "",
            "observer_login": user.get("login") or "",
            "observed_on": observation.get("observed_on") or "",
        })
        seen_photo_ids.add(photo_id)
        seen_observation_ids.add(observation_id)
    return candidates


def collect_manifest(
    species_rows: list[dict[str, Any]],
    per_page: int = 200,
    max_pages_per_species: int = 30,
    request_pause: float = 1.0,
    checkpoint_path: Path | None = None,
) -> list[dict[str, Any]]:
    # Save after every species so a network interruption does not discard earlier work.
    manifest = load_manifest(checkpoint_path) if checkpoint_path and checkpoint_path.exists() else []
    for index, species in enumerate(species_rows, start=1):
        existing = [
            row for row in manifest
            if row.get("species_name") == species["species_name"]
        ]
        if len(existing) >= species["target_count"]:
            print("[{}/{}] Already have {} for {}; skipping.".format(
                index, len(species_rows), len(existing), species["species_name"]
            ))
            continue

        print("[{}/{}] Finding {} (target: {}, already saved: {})".format(
            index, len(species_rows), species["species_name"],
            species["target_count"], len(existing)
        ))
        try:
            taxon_id = resolve_taxon_id(species["species_name"])
        except ValueError as error:
            print("  TAXON LOOKUP WARNING: {}".format(error))
            print("  Keeping checkpoint and continuing to the next species.")
            continue
        species_candidates = list(existing)
        seen_photo_ids = {int(row["photo_id"]) for row in existing}
        seen_observation_ids = {int(row["observation_id"]) for row in existing}
        for page in range(1, max_pages_per_species + 1):
            payload = api_get_json("observations", {
                "taxon_id": taxon_id,
                "quality_grade": "research",
                "photos": "true",
                "photo_license": "cc0,cc-by",
                "per_page": per_page,
                "page": page,
                "order": "desc",
                "order_by": "observed_on",
            })
            observations = payload.get("results", [])
            if not observations:
                break
            remaining = extract_observation_candidates(
                observations, species, seen_photo_ids, seen_observation_ids
            )
            species_candidates.extend(remaining)
            if len(species_candidates) >= species["target_count"]:
                break
            if len(observations) < per_page:
                break
            time.sleep(request_pause)
        selected = species_candidates[:species["target_count"]]
        manifest = [
            row for row in manifest
            if row.get("species_name") != species["species_name"]
        ] + selected
        print("  Eligible unique observations: {} / {}".format(
            len(selected), species["target_count"]
        ))
        if checkpoint_path:
            write_csv(manifest, checkpoint_path, MANIFEST_FIELDS)
            print("  Checkpoint saved: {}".format(checkpoint_path))
        time.sleep(request_pause)
    return manifest


def write_csv(rows: list[dict[str, Any]], path: Path, fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def load_manifest(path: Path) -> list[dict[str, Any]]:
    required = set(MANIFEST_FIELDS)
    with path.open("r", newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames or not required.issubset(reader.fieldnames):
            raise ValueError("{} is not a valid iNaturalist photo manifest.".format(path))
        return list(reader)


def is_valid_image(content: bytes) -> bool:
    try:
        with Image.open(io.BytesIO(content)) as image:
            image.verify()
        return True
    except (UnidentifiedImageError, OSError, ValueError):
        return False


def download_image_bytes(
    url: str,
    retries: int = 4,
    timeout: int = 60,
) -> bytes:
    """Download one image, retrying transient network and server failures."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    transient_errors = (
        urllib.error.URLError, TimeoutError, socket.timeout,
        ConnectionResetError, ConnectionAbortedError, BrokenPipeError,
        http.client.IncompleteRead, http.client.RemoteDisconnected,
    )
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return response.read()
        except urllib.error.HTTPError as error:
            if error.code not in (429, 500, 502, 503, 504) or attempt == retries - 1:
                raise
            delay = min(45, 2 ** (attempt + 1))
            print("Image server returned HTTP {}; retrying in {}s".format(error.code, delay))
            time.sleep(delay)
        except transient_errors as error:
            if attempt == retries - 1:
                raise
            delay = min(45, 2 ** (attempt + 1))
            print("Temporary image download error ({}); retrying in {}s".format(
                error.__class__.__name__, delay
            ))
            time.sleep(delay)
    raise RuntimeError("Image download failed after retries")


    downloaded = []
    for index, row in enumerate(manifest, start=1):
        destination_dir = output_dir / safe_class_dir(row["species_name"])
        destination_dir.mkdir(parents=True, exist_ok=True)
        extension = Path(urlparse(row["image_url"]).path).suffix.lower()
        if extension not in {".jpg", ".jpeg", ".png"}:
            extension = ".jpg"
        destination = destination_dir / "{}{}".format(row["photo_id"], extension)
        if destination.exists() and destination.stat().st_size > 0:
            print("[{}/{}] Already exists: {}".format(index, len(manifest), destination))
            saved = dict(row)
            saved["saved_path"] = destination.as_posix()
            downloaded.append(saved)
            continue
        try:
            content = download_image_bytes(row["image_url"])
        except (
            urllib.error.URLError, TimeoutError, socket.timeout,
            ConnectionResetError, ConnectionAbortedError, BrokenPipeError,
            http.client.IncompleteRead, http.client.RemoteDisconnected,
        ) as error:
            print("Failed to download photo {} after retries: {}".format(row["photo_id"], error))
            continue
        if not is_valid_image(content):
            print("Skipped invalid image for photo {}".format(row["photo_id"]))
            continue
        temporary = destination.with_suffix(".jpg.part")
        temporary.write_bytes(content)
        temporary.replace(destination)
        saved = dict(row)
        saved["saved_path"] = destination.as_posix()
        downloaded.append(saved)
        if index % 25 == 0 or index == len(manifest):
            print("Downloaded {}/{} images".format(index, len(manifest)))
        time.sleep(pause)
    return downloaded


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Prepare or download individually licensed iNaturalist Open Data photos."
    )
    parser.add_argument("--species-csv", type=Path, default=DEFAULT_SPECIES_CSV)
    parser.add_argument("--manifest-output", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--metadata-output", type=Path, default=DEFAULT_METADATA)
    parser.add_argument("--images-per-species", type=int, default=None)
    parser.add_argument("--max-pages-per-species", type=int, default=30)
    parser.add_argument("--request-pause", type=float, default=1.0)
    parser.add_argument(
        "--download", action="store_true",
        help="Explicitly download the individually selected CC0/CC BY photos.",
    )
    args = parser.parse_args()

    species_rows = load_selected_species(args.species_csv, args.images_per_species)
    print("Approved species: {}".format(len(species_rows)))
    print("Target images: {}".format(sum(row["target_count"] for row in species_rows)))
    print("Source: iNaturalist API + individually hosted Open Data photos (CC0 / CC BY)")

    if args.download:
        if not args.manifest_output.exists():
            raise FileNotFoundError(
                "No reviewed manifest found at {}. Run the script without --download first.".format(
                    args.manifest_output
                )
            )
        manifest = load_manifest(args.manifest_output)
        print("Using your existing reviewed manifest: {}".format(args.manifest_output))
    else:
        manifest = collect_manifest(
            species_rows,
            max_pages_per_species=args.max_pages_per_species,
            request_pause=args.request_pause,
            checkpoint_path=args.manifest_output,
        )
        write_csv(manifest, args.manifest_output, MANIFEST_FIELDS)
        counts = Counter(row["species_name"] for row in manifest)
        print("\nCandidate manifest: {}".format(args.manifest_output))
        print("Eligible candidates: {} / {}".format(
            len(manifest), sum(row["target_count"] for row in species_rows)
        ))
        incomplete = [
            "{} ({}/{})".format(row["species_name"], counts[row["species_name"]], row["target_count"])
            for row in species_rows if counts[row["species_name"]] < row["target_count"]
        ]
        if incomplete:
            print("WARNING: insufficient eligible observations for: " + "; ".join(incomplete))
        print("\nMANIFEST-ONLY MODE: no image files were downloaded.")
        print("Review the manifest, then rerun with --download to fetch these exact individual images.")
        return

    downloaded = download_manifest_images(manifest, args.output_dir)
    write_csv(downloaded, args.metadata_output, OUTPUT_FIELDS)
    downloaded_counts = Counter(row["species_name"] for row in downloaded)
    print("\nVerified images downloaded: {} / {}".format(len(downloaded), len(manifest)))
    print("Image metadata: {}".format(args.metadata_output))
    missing = [
        "{} ({}/{})".format(row["species_name"], downloaded_counts[row["species_name"]], row["target_count"])
        for row in species_rows if downloaded_counts[row["species_name"]] < row["target_count"]
    ]
    if missing:
        print("WARNING: some species are incomplete: " + "; ".join(missing))
        raise SystemExit(1)
    print("All requested images were downloaded and passed basic image verification.")


if __name__ == "__main__":
    main()
    downloaded = []
    for index, row in enumerate(manifest, start=1):
        destination_dir = output_dir / safe_class_dir(row["species_name"])
        destination_dir.mkdir(parents=True, exist_ok=True)
        extension = Path(urlparse(row["image_url"]).path).suffix.lower()
        if extension not in {".jpg", ".jpeg", ".png"}:
            extension = ".jpg"
        destination = destination_dir / "{}{}".format(row["photo_id"], extension)
        if destination.exists() and destination.stat().st_size > 0:
            print("[{}/{}] Already exists: {}".format(index, len(manifest), destination))
            saved = dict(row)
            saved["saved_path"] = destination.as_posix()
            downloaded.append(saved)
            continue
        request = urllib.request.Request(
            row["image_url"], headers={"User-Agent": USER_AGENT}
        )
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                content = response.read()
        except (urllib.error.URLError, TimeoutError) as error:
            print("Failed to download photo {}: {}".format(row["photo_id"], error))
            continue
        if not is_valid_image(content):
            print("Skipped invalid image for photo {}".format(row["photo_id"]))
            continue
        temporary = destination.with_suffix(".jpg.part")
        temporary.write_bytes(content)
        temporary.replace(destination)
        saved = dict(row)
        saved["saved_path"] = destination.as_posix()
        downloaded.append(saved)
        if index % 25 == 0 or index == len(manifest):
            print("Downloaded {}/{} images".format(index, len(manifest)))
        time.sleep(pause)
    return downloaded


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Prepare or download individually licensed iNaturalist Open Data photos."
    )
    parser.add_argument("--species-csv", type=Path, default=DEFAULT_SPECIES_CSV)
    parser.add_argument("--manifest-output", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--metadata-output", type=Path, default=DEFAULT_METADATA)
    parser.add_argument("--images-per-species", type=int, default=None)
    parser.add_argument("--max-pages-per-species", type=int, default=30)
    parser.add_argument("--request-pause", type=float, default=1.0)
    parser.add_argument(
        "--download", action="store_true",
        help="Explicitly download the individually selected CC0/CC BY photos.",
    )
    args = parser.parse_args()

    species_rows = load_selected_species(args.species_csv, args.images_per_species)
    print("Approved species: {}".format(len(species_rows)))
    print("Target images: {}".format(sum(row["target_count"] for row in species_rows)))
    print("Source: iNaturalist API + individually hosted Open Data photos (CC0 / CC BY)")

    if args.download:
        if not args.manifest_output.exists():
            raise FileNotFoundError(
                "No reviewed manifest found at {}. Run the script without --download first.".format(
                    args.manifest_output
                )
            )
        manifest = load_manifest(args.manifest_output)
        print("Using your existing reviewed manifest: {}".format(args.manifest_output))
    else:
        manifest = collect_manifest(
            species_rows,
            max_pages_per_species=args.max_pages_per_species,
            request_pause=args.request_pause,
            checkpoint_path=args.manifest_output,
        )
        write_csv(manifest, args.manifest_output, MANIFEST_FIELDS)
        counts = Counter(row["species_name"] for row in manifest)
        print("\nCandidate manifest: {}".format(args.manifest_output))
        print("Eligible candidates: {} / {}".format(
            len(manifest), sum(row["target_count"] for row in species_rows)
        ))
        incomplete = [
            "{} ({}/{})".format(row["species_name"], counts[row["species_name"]], row["target_count"])
            for row in species_rows if counts[row["species_name"]] < row["target_count"]
        ]
        if incomplete:
            print("WARNING: insufficient eligible observations for: " + "; ".join(incomplete))
        print("\nMANIFEST-ONLY MODE: no image files were downloaded.")
        print("Review the manifest, then rerun with --download to fetch these exact individual images.")
        return

    downloaded = download_manifest_images(manifest, args.output_dir)
    write_csv(downloaded, args.metadata_output, OUTPUT_FIELDS)
    downloaded_counts = Counter(row["species_name"] for row in downloaded)
    print("\nVerified images downloaded: {} / {}".format(len(downloaded), len(manifest)))
    print("Image metadata: {}".format(args.metadata_output))
    missing = [
        "{} ({}/{})".format(row["species_name"], downloaded_counts[row["species_name"]], row["target_count"])
        for row in species_rows if downloaded_counts[row["species_name"]] < row["target_count"]
    ]
    if missing:
        print("WARNING: some species are incomplete: " + "; ".join(missing))
        raise SystemExit(1)
    print("All requested images were downloaded and passed basic image verification.")


if __name__ == "__main__":
    main()
