# Dataset strategy

## Goal

Build a reproducible, legally responsible image-classification dataset for a global wildlife explorer. The first training experiment uses 30 animal species selected from iNaturalist 2021 Mini taxonomy metadata.

## Preferred image source: iNaturalist Open Data

The original iNaturalist 2021 Mini image archive is approximately 42 GB. The preferred acquisition route is the iNaturalist public API plus individually hosted iNaturalist Open Data photos:

- Open Data documentation: https://github.com/inaturalist/inaturalist-open-data
- AWS Open Data registry: https://registry.opendata.aws/inaturalist-open-data/
- API documentation: https://api.inaturalist.org/v1/docs/
- Photo URLs must use the Open Data S3 host and each photo must carry an allowed individual licence.

The acquisition script queries research-grade observations, checks exact scientific-name matches, accepts only CC0 or CC BY photos hosted in the Open Data bucket, and selects at most one image per observation. It first creates a metadata-only manifest; no images are downloaded until the reviewed manifest is explicitly passed to the downloader.

## Curated first-model selection

The initial class balance is 8 mammals, 7 birds, 5 reptiles, 3 amphibians, 4 fishes, and 3 invertebrates. This is a practical prototype, not a representative sample of global biodiversity.

Selection rules:
1. Exclude Plantae and Fungi.
2. Assign vertebrates using taxonomic class, including cartilaginous fish as fish.
3. Assign insects, arachnids, mollusks, and other non-vertebrate Animalia categories to invertebrates only when taxonomy supports that classification.
4. Exclude common-name categories containing "mite" or "tick".
5. Prefer new families and orders, and preserve broad subgroup diversity where possible.
6. Record scientific name, common name, taxonomy, selection group, diversity subgroup, and annotation image count for review.

## Availability review and replacements

The first API availability check found five original classes below the 50-photo target: Cheetah (6), White Rhinoceros (9), Lesser Redpoll (0), Shikra (0), and Sleepy Orange (0). The reserve candidates were checked using the same exact-taxon, Open Data-host, and CC0/CC BY rules.

The replacement plan preserves the original animal-group balance:

| Original class | Replacement | Eligible photos |
|---|---|---:|
| Cheetah | Pronghorn (*Antilocapra americana*) | 50 |
| White Rhinoceros | Minke Whale (*Balaenoptera acutorostrata*) | 50 |
| Lesser Redpoll | Rifleman (*Acanthisitta chloris*) | 50 |
| Shikra | Yellow-rumped Thornbill (*Acanthiza chrysorrhoa*) | 50 |
| Sleepy Orange | Two-striped Planthopper (*Acanalonia bivittata*) | 50 |

The other 25 original classes each have 50 eligible photos. One reserve candidate, Green Crested Lizard (*Bronchocela cristatella*), had only 17/50 and is not selected.

Build the final 30-class species list and 1,500-row metadata manifest:

    python -m scripts.build_final_manifest

This creates `data/metadata/final_30_species.csv` and `data/metadata/final_inat_api_manifest.csv`. The builder validates 30 unique classes, exactly 50 rows per class, unique photo and observation IDs, allowed licences, and the original 8/7/5/3/4/3 group balance. It does not download images.

Review the final metadata and then download the selected images:

    python -m scripts.acquire_inat_api --species-csv data/metadata/final_30_species.csv --manifest-output data/metadata/final_inat_api_manifest.csv --download

CC BY images require attribution. Do not commit raw images or dataset archives to GitHub.

## Reproducible selection and reserve commands

Generate the original 30 classes and five reserve candidates per group:

    python -m scripts.select_inat_species --annotations data/external/train_mini.json.tar.gz --output data/metadata/initial_30_species.csv --alternates-output data/metadata/reserve_species.csv --alternates-per-group 5

Generate the original candidate manifest:

    python -m scripts.acquire_inat_api

Generate reserve availability separately:

    python -m scripts.acquire_inat_api --species-csv data/metadata/reserve_species.csv --manifest-output data/metadata/reserve_inat_api_manifest.csv --images-per-species 50

The older archive-based acquisition command remains available for reproducibility but is not the preferred route:

    python -m scripts.acquire_inat_images

## Licensing and attribution

- iNaturalist photos have individual licences; dataset availability is not blanket permission.
- The acquisition script permits only CC0 and CC BY photos and preserves photo-level attribution, observation URL, licence code, and source ID.
- CC BY requires appropriate attribution; it is not public domain.
- Do not redistribute source images through this GitHub repository.
- Preserve image-level licence, creator attribution, observation URL, and source identifier.

## Dataset audit

After permitted images are downloaded into class folders under `data/raw/`:

    python -m scripts.inspect_dataset --data-dir data/raw
    python -m scripts.create_split_manifest --data-dir data/raw

Splits are reproducible and stratified by class. For stronger evaluation, deduplicate near-identical images and, where metadata permits, keep related observations or photographers within a single split.

## Responsible use

A model prediction is not a reliable basis for wildlife handling or conservation decisions. Avoid publishing precise locations of threatened wildlife. Record sources and the date checked for conservation information.
