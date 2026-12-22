# Dataset metadata

This folder is for small, reproducible metadata files only. Do not commit raw photographs or large dataset archives.

## iNaturalist 2021 Mini

The mini image archive is approximately 42 GB. Start with the annotation archive (approximately 45 MB) to inspect classes and taxonomy before downloading images.

Official source: https://github.com/visipedia/inat_comp/tree/master/2021

Annotation archive: https://ml-inat-competition-datasets.s3.amazonaws.com/2021/train_mini.json.tar.gz

Run:

    python -m scripts.select_inat_species --annotations data/external/train_mini.json.tar.gz --output data/metadata/initial_30_species.csv --limit 30

The selector uses taxonomic class, order, family, and common name fields when available. It aims for a varied mix of mammals, birds, reptiles, amphibians, fishes, and invertebrates, and prefers distinct families and orders within each group. Inspect the generated CSV; it is a candidate list for human approval, not an automatic final taxonomy.

The output is generated locally and ignored by Git. Do not commit dataset archives or source images.

## Licensing and attribution

The iNaturalist 2021 competition dataset has its own terms of use. Individual photographs can have different licences. Do not infer image-level reuse rights from the dataset name. Before training or redistribution, verify the applicable dataset terms and each image's licence. Preserve attribution, licence, and source identifiers for every acquired image.

Official guidance: https://help.inaturalist.org/en/support/solutions/articles/151000233085-how-to-download-a-photo-from-inaturalist
