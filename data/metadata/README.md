# Dataset metadata

This folder is for small, reproducible metadata files only. Do not commit raw photographs or large dataset archives.

## iNaturalist 2021 Mini: metadata-first workflow

The mini image archive is approximately 42 GB, so do not download it just to discover which species it contains. Start with the much smaller annotations archive from the official iNaturalist 2021 competition release.

Official source: https://github.com/visipedia/inat_comp/tree/master/2021

Official mini annotation archive: https://ml-inat-competition-datasets.s3.amazonaws.com/2021/train_mini.json.tar.gz

After downloading the annotation archive to an ignored local location, run:

    python -m scripts.select_inat_species --annotations data/external/train_mini.json.tar.gz --output data/metadata/initial_30_species.csv --limit 30

The tool filters to the Animalia supercategory and writes up to 30 candidates. Since the mini dataset provides 50 training examples per species, image counts will generally tie; species names provide a deterministic tie-breaker. This is not an ecological ranking. Review the list and approve a diverse set of 30 classes before downloading images.

The CSV is generated locally and is not committed by default. The repository contains no downloaded source images.

## Licensing and attribution

The iNaturalist 2021 competition dataset has its own terms of use. Individual iNaturalist photographs can also have different licences. Do not infer image-level reuse rights from the dataset name. Before training or redistribution, verify the applicable dataset terms and each image's licence. Keep source metadata and attribution records alongside locally acquired images.

Official iNaturalist guidance on checking a photo's licence and attribution:
https://help.inaturalist.org/en/support/solutions/articles/151000233085-how-to-download-a-photo-from-inaturalist
