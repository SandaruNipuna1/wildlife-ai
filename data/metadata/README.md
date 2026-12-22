# Dataset metadata

This folder is for small, reproducible metadata files only. Do not commit raw photographs or large dataset archives.

## Preferred acquisition source: iNaturalist Open Data

The preferred first-prototype acquisition path is the iNaturalist API plus its Open Data S3 photo bucket:

- Open Data documentation: https://github.com/inaturalist/inaturalist-open-data
- AWS Open Data registry: https://registry.opendata.aws/inaturalist-open-data/
- API documentation: https://api.inaturalist.org/v1/docs/
- Photo files are individually addressable by photo ID. The Open Data bucket offers medium images (maximum 500 px) and other sizes.
- The photo URL host inaturalist-open-data.s3.amazonaws.com identifies photos shared under open licenses. The API also returns per-photo license and attribution metadata.

This avoids streaming the approximately 42 GB iNaturalist 2021 Mini image archive. It does not mean every iNaturalist photo is reusable: this pipeline deliberately accepts only CC0 and CC BY photos, skips photos hosted on static.inaturalist.org, and stores attribution and source-observation information. CC BY still requires attribution. Review the individual photo page and applicable license before any reuse or redistribution.

## Prepare a candidate manifest (no image files downloaded)

Keep the approved 30-species CSV at data/metadata/initial_30_species.csv, then run:

    python -m scripts.acquire_inat_api

This contacts the public iNaturalist API, resolves each scientific name, and prepares data/metadata/inat_api_manifest.csv. It selects research-grade observations, exact species matches, at most one photo per observation, and up to the requested image_count per species. It does not download image files. The script retries temporary network failures and checkpoints the manifest after each completed species, so a later interruption does not discard earlier species results. Rerun the same command to continue; species already at their target are skipped.

If a species has fewer eligible observations, the script reports the shortfall rather than silently substituting another species. Review the generated manifest before proceeding.

## Download the selected images

After reviewing the candidate manifest and confirming the intended use is compatible with the recorded licenses, run:

    python -m scripts.acquire_inat_api --download

Images are downloaded individually at medium size to data/raw/<species_name>/. This is a series of individual photo requests, not a 42 GB archive transfer. The script verifies each image and writes data/metadata/acquired_images.csv.

Optional controls:

    python -m scripts.acquire_inat_api --images-per-species 20
    python -m scripts.acquire_inat_api --max-pages-per-species 50
    python -m scripts.acquire_inat_api --request-pause 1.5

The manifest records photo ID, observation ID and URL, source image URL, license code, attribution, observer login, and observation date. It deliberately omits precise coordinates. The script chooses no more than one image per observation to reduce near-duplicate images from the same observation.

The previous iNaturalist 2021 Mini archive-based script remains available for reproducibility, but its image archive requires streaming a large compressed tarball and is not the recommended acquisition route.

## Licensing and attribution

- iNaturalist Open Data includes photos under different open licenses; each photo's license applies individually.
- This script currently accepts only CC0 and CC BY, not CC BY-NC, CC BY-SA, or unlicensed photos.
- CC BY requires appropriate attribution. Preserve the photographer attribution and link to the observation.
- Do not redistribute source photographs through this GitHub repository.
- Dataset availability is not blanket permission for every use. Check licenses before using images in public demos, model releases, or other downstream distributions.

## After acquisition

Audit the downloaded images:

    python -m scripts.inspect_dataset --data-dir data/raw

Create reproducible train/validation/test splits:

    python -m scripts.create_split_manifest --data-dir data/raw

For stronger evaluation, deduplicate near-identical images and, where metadata permits, keep related observations or photographers within a single split.
