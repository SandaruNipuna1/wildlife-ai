# Dataset metadata

This folder is for small, reproducible metadata files only. Do not commit raw photographs or large dataset archives.

## iNaturalist 2021 Mini

- Official competition page: https://github.com/visipedia/inat_comp/tree/master/2021
- Annotation archive: https://ml-inat-competition-datasets.s3.amazonaws.com/2021/train_mini.json.tar.gz
- Image archive: https://ml-inat-competition-datasets.s3.amazonaws.com/2021/train_mini.tar.gz

Start with the annotation archive (approximately 45 MB) to inspect classes and taxonomy:

    python -m scripts.select_inat_species --annotations data/external/train_mini.json.tar.gz --output data/metadata/initial_30_species.csv --limit 30

## Selective image acquisition

The image archive is one gzip-compressed tar file, not a set of independently downloadable per-species files. The metadata contains archive paths and image IDs, not individual public image URLs. Therefore, extracting only 1,500 images still requires streaming through the archive and may transfer up to approximately 42 GB. The acquisition script does not save the compressed archive to disk; it writes only the selected, verified images.

First run a no-network dry run:

    python -m scripts.acquire_inat_images

This reads the local annotation archive and approved species CSV, checks the requested image count, and prints the transfer warning. It does not make a network request or download images.

Only after reviewing and accepting the bandwidth cost, run:

    python -m scripts.acquire_inat_images --confirm-full-archive-download

Optional paths can be supplied with --annotations, --species-csv, --output-dir, and --metadata-output. The default output is data/raw/<species_name>/ and the image-level metadata is written to data/metadata/acquired_images.csv.

The script preserves the dataset's license code, rights holder, observation date, image ID, and archive filename. It deliberately does not copy precise latitude/longitude into the local acquisition manifest. It verifies each extracted image and stops reading the archive once all requested images are found. The archive is streamed, not stored locally. The raw images and generated CSV are ignored by Git.

## Licensing and attribution

- Review the dataset release terms on the official competition page before downloading or using the images.
- iNaturalist photos may have different individual licences. Dataset availability is not a blanket reuse permission.
- Preserve image-level licence code, creator attribution, observation date, and source identifier.
- Do not redistribute source images through this GitHub repository.
- The numeric license code is preserved as provided by the dataset; do not interpret it as permission without checking the corresponding licence and dataset terms.

## After acquisition

Audit the downloaded images:

    python -m scripts.inspect_dataset --data-dir data/raw

Create reproducible train/validation/test splits:

    python -m scripts.create_split_manifest --data-dir data/raw

For stronger evaluation, deduplicate near-identical images and, where metadata permits, keep related observations or photographers within a single split.
