# Dataset strategy

## Goal

Build a reproducible, legally responsible image-classification dataset for a global wildlife explorer. The first training experiment uses 30 animal species selected from iNaturalist 2021 Mini.

## Chosen source: iNaturalist 2021 Mini

- Official competition page: https://github.com/visipedia/inat_comp/tree/master/2021
- Dataset documentation: https://www.tensorflow.org/datasets/catalog/i_naturalist2021
- The mini training split contains 50 examples per species across 10,000 species (500,000 images).
- The mini image archive is approximately 42 GB; its annotation archive is approximately 45 MB. We use metadata-first discovery and do not download the image archive at this stage.
- The full training set and mini set overlap; do not combine them as independent observations.

## Correct taxonomic filtering

The dataset does not use one single supercategory label for all animals. It includes separate labels such as Mammals, Birds, Reptiles, Amphibians, Ray-finned fishes, Insects, Arachnids, Mollusks, and Animalia (other animals). Plants and fungi are separate supercategories.

The first selector version filtered only the literal label Animalia. That returned just the 142-species "other Animalia" group and accidentally excluded the major animal groups. The current selector excludes Plantae and Fungi, then includes the remaining animal supercategories.

## Initial 30-class selection targets

The selector uses transparent provisional targets:
- Mammals: 8
- Birds: 7
- Reptiles: 5
- Amphibians: 3
- Ray-finned fishes: 4
- Invertebrates: 3

Invertebrates are drawn from the dataset's Animalia, Insects, Arachnids, and Mollusks supercategories. If a group does not have enough available categories, remaining slots are filled from other eligible animal groups. The CSV records both the original dataset supercategory and the selection group.

These targets are a first-pass project design, not a claim that the dataset is balanced or representative of biodiversity. Review the actual species names before acquiring images.

## Metadata-first command

Download the official train_mini.json.tar.gz annotation archive and save it locally under data/external/. Then run:

    python -m scripts.select_inat_species --annotations data/external/train_mini.json.tar.gz --output data/metadata/initial_30_species.csv --limit 30

The script reports the available species by supercategory and the selected group counts. It does not download images or send data to GitHub. Generated CSVs and local archives are ignored by Git.

## Image acquisition decision

Do not download the 42 GB mini image archive automatically. First inspect and approve the 30-class manifest, confirm the applicable dataset terms, and decide whether local disk and network budgets are suitable. A later selective extraction stage can extract only chosen class folders from a locally available archive.

## Licensing and attribution

- Review the dataset release terms on the official competition page.
- iNaturalist photos may have different individual licences. Dataset availability is not a blanket reuse permission.
- Preserve image-level licence, creator attribution, observation URL, and source identifier whenever available.
- Do not redistribute source images through this GitHub repository.
- CUB-200-2011 is an optional bird benchmark only; its official page restricts image use to non-commercial research and educational purposes.

## Existing local data workflow

After permitted images are acquired into class folders under data/raw/:

    python -m scripts.inspect_dataset --data-dir data/raw
    python -m scripts.create_split_manifest --data-dir data/raw

Splits are reproducible and stratified by class. For stronger evaluation, deduplicate near-identical images and, where metadata permits, keep related observations or photographers within a single split.

## Responsible use

A model prediction is not a reliable basis for wildlife handling or conservation decisions. Avoid publishing precise locations of threatened wildlife. Record sources and the date checked for conservation information.
