# Dataset strategy

## Goal

Build a reproducible, legally responsible image-classification dataset for a global wildlife explorer. The first training experiment will use 30 animal species selected from iNaturalist 2021 Mini.

## Chosen source: iNaturalist 2021 Mini

- Official competition page: https://github.com/visipedia/inat_comp/tree/master/2021
- Dataset documentation: https://www.tensorflow.org/datasets/catalog/i_naturalist2021
- The mini training split contains 50 examples per species across 10,000 species (500,000 images).
- The mini image archive is approximately 42 GB; its annotation archive is approximately 45 MB. We therefore use metadata-first discovery and do not download the image archive at this stage.
- The full training set and mini set overlap; do not combine them as independent observations.

## Initial 30-class candidate selection

Run scripts/select_inat_species.py against the mini annotations archive. It filters categories to the Animalia supercategory, counts annotations by species, and writes up to 30 candidates to a CSV.

Important: because the mini release is designed to provide 50 training examples per species, image counts will usually tie. The script uses species-name ordering as a deterministic tie-breaker; this is not an ecological ranking or a recommendation that the first 30 names are the best project classes.

Treat the CSV as a candidate list. Review the available species and deliberately approve a diverse set of 30, aiming for useful representation across mammals, birds, reptiles, amphibians, fish, and invertebrates where the source permits. The approved class manifest should be reviewed before image acquisition.

## Metadata-first command

Download the official train_mini.json.tar.gz annotation archive from the competition page and save it locally under data/external/. Then run:

    python -m scripts.select_inat_species --annotations data/external/train_mini.json.tar.gz --output data/metadata/initial_30_species.csv --limit 30

The tool also accepts an extracted train_mini.json file. It does not download images or send data to GitHub. Generated CSVs and local archives are ignored by Git.

## Image acquisition decision

Do not download the 42 GB mini image archive automatically. First inspect and approve the 30-class candidate manifest, confirm the applicable dataset terms, and decide whether local disk and network budgets are suitable. A later selective extraction stage can extract only chosen class folders from a locally available archive.

## Licensing and attribution

- The dataset release has its own terms of use; review the official competition page before use.
- iNaturalist photos may have different individual licences. The platform's default licence is not a guarantee that every photo is reusable for every purpose.
- Preserve image-level licence, creator attribution, observation URL, and source identifier whenever available.
- Do not redistribute source images through this GitHub repository.
- CUB-200-2011 is an optional bird benchmark only; its official page restricts image use to non-commercial research and educational purposes.

## Existing local data workflow

The image audit and split-manifest tools expect class folders under data/raw/, with one folder per species. After permitted images are acquired:

    python -m scripts.inspect_dataset --data-dir data/raw
    python -m scripts.create_split_manifest --data-dir data/raw

Splits are reproducible and stratified by class. For stronger evaluation, deduplicate near-identical images and, where metadata permits, keep related observations or photographers within a single split.

## Responsible use

A model prediction is not a reliable basis for wildlife handling or conservation decisions. Avoid publishing precise locations of threatened wildlife. Record sources and the date checked for conservation information.
