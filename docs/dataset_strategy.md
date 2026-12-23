# Dataset strategy

## Goal

Build a reproducible, legally responsible image-classification dataset for a global wildlife explorer. The first training experiment uses 30 animal species selected from iNaturalist 2021 Mini taxonomy metadata.

## Preferred image source: iNaturalist Open Data

The original iNaturalist 2021 Mini image archive is approximately 42 GB and is a single gzip-compressed tar file. Selective extraction still requires streaming through that archive, so it is not an efficient way to obtain only 1,500 images.

The preferred acquisition route is now the iNaturalist public API plus the iNaturalist Open Data S3 bucket:

- Open Data documentation: https://github.com/inaturalist/inaturalist-open-data
- AWS Open Data registry: https://registry.opendata.aws/inaturalist-open-data/
- API documentation: https://api.inaturalist.org/v1/docs/
- Individual photo IDs map to image files in the S3 bucket, with medium images up to 500 px.
- The Open Data bucket contains images shared under open licenses. The source URL host and per-photo license metadata must both be checked.

The new scripts/acquire_inat_api.py resolves each approved scientific name to an iNaturalist taxon, queries research-grade observations, accepts exact species matches and only CC0 or CC BY photos hosted in the Open Data bucket, and selects at most one image per observation. It prepares a CSV manifest before downloading anything. This avoids the 42 GB archive stream; the eventual transfer is limited to the individually selected image files, though the number and size of requests depend on available observations.

## Curated first-model selection

The first 30 classes are a practical prototype, not a representative sample of global biodiversity. The selector uses the iNaturalist category taxonomy to improve variety and avoid classes that are unusually difficult to photograph consistently for an initial image-classification experiment.

Selection rules:
1. Exclude Plantae and Fungi.
2. Assign vertebrates using taxonomic class, including cartilaginous fish (sharks and rays) as fish even when the dataset supercategory is Animalia.
3. Assign insects, arachnids, mollusks, and other non-vertebrate Animalia categories to invertebrates only when their taxonomy supports that classification.
4. Exclude common-name categories containing "mite" or "tick" from this first visual-classification prototype.
5. Apply provisional targets: 8 mammals, 7 birds, 5 reptiles, 3 amphibians, 4 fishes, and 3 invertebrates.
6. For fish and invertebrates, select across available broad subgroups first (for example, ray-finned and cartilaginous fishes; insects, arachnids, and mollusks), then fill remaining places while preferring unrepresented families and orders.
7. For other groups, prefer a new family, then a new order, before selecting another species from an already represented family.
8. Save scientific name, common name, supercategory, class, order, family, selection group, diversity subgroup, and image count for human review.

## Metadata and image acquisition commands

The original annotation workflow remains available:

    python -m scripts.select_inat_species --annotations data/external/train_mini.json.tar.gz --output data/metadata/initial_30_species.csv --limit 30

To create a reserve list of up to five additional candidates per animal group (useful when a selected class has too few eligible open-data photos):

    python -m scripts.select_inat_species --annotations data/external/train_mini.json.tar.gz --output data/metadata/initial_30_species.csv --alternates-output data/metadata/reserve_species.csv --alternates-per-group 5

Reserve species are shortlisted using annotation counts, but must still pass the same live API, exact-taxon, Open Data host, and CC0/CC BY checks. They are not automatically approved replacements.

Prepare a no-image-download candidate manifest from iNaturalist Open Data:

    python -m scripts.acquire_inat_api

After reviewing the candidate manifest and licenses, explicitly download the selected individual photos:

    python -m scripts.acquire_inat_api --download

The older archive-based command remains for reproducibility but is not the preferred route:

    python -m scripts.acquire_inat_images

Generated CSVs and local archives are ignored by Git. Raw photographs must not be committed to this repository.

## Licensing and attribution

- iNaturalist photos have individual licenses; dataset availability is not blanket permission.
- The API downloader currently permits only CC0 and CC BY photos, and preserves photo-level attribution, observation URL, license code, and source ID.
- CC BY requires appropriate attribution. Do not treat CC BY as public domain.
- Do not redistribute source images through this GitHub repository.
- Preserve image-level license, creator attribution, observation URL, and source identifier whenever available.
- This is a prototype dataset, not a representative sample of wildlife diversity.

## Existing local data workflow

After permitted images are acquired into class folders under data/raw/:

    python -m scripts.inspect_dataset --data-dir data/raw
    python -m scripts.create_split_manifest --data-dir data/raw

Splits are reproducible and stratified by class. For stronger evaluation, deduplicate near-identical images and, where metadata permits, keep related observations or photographers within a single split.

## Responsible use

A model prediction is not a reliable basis for wildlife handling or conservation decisions. Avoid publishing precise locations of threatened wildlife. Record sources and the date checked for conservation information.
