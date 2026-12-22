# Dataset strategy

## Goal

Build a reproducible, legally responsible image-classification dataset for a global wildlife explorer. The first training experiment uses 30 animal species selected from iNaturalist 2021 Mini.

## Chosen source: iNaturalist 2021 Mini

- Official competition page: https://github.com/visipedia/inat_comp/tree/master/2021
- Dataset documentation: https://www.tensorflow.org/datasets/catalog/i_naturalist2021
- The mini training split contains 50 examples per species across 10,000 species (500,000 images).
- The mini image archive is approximately 42 GB; its annotation archive is approximately 45 MB. We use metadata-first discovery and do not download the image archive at this stage.
- The full training set and mini set overlap; do not combine them as independent observations.

## Taxonomy-aware selection

The annotation categories include taxonomic metadata such as class, order, family, and common name. The selector uses these fields to avoid choosing many near-identical species from one family or order, and to cover major fish and invertebrate subgroups where the source metadata allows it.

The selection process:
1. Excludes Plantae and Fungi.
2. Assigns vertebrates using their taxonomic class, including cartilaginous fish (sharks and rays) as fish even when the dataset supercategory is Animalia.
3. Assigns insects, arachnids, mollusks, and other non-vertebrate Animalia categories to invertebrates only when their taxonomy supports that classification.
4. Applies provisional targets: 8 mammals, 7 birds, 5 reptiles, 3 amphibians, 4 fishes, and 3 invertebrates.
5. For fish and invertebrates, first selects across available broad subgroups (for example, ray-finned and cartilaginous fishes; insects, arachnids, and mollusks), then fills remaining places using family/order diversity.
6. For other groups, prefers a new family, then a new order, before selecting another species from an already represented family.
7. Writes scientific name, common name, supercategory, class, order, family, selection group, diversity subgroup, and image count to the CSV for human review.

The group targets are project design choices, not a claim that the dataset is balanced or representative of biodiversity. Subgroup coverage depends on eligible examples in the annotation file. Some source categories may not contain full taxonomy fields; the script reports missing order/family metadata for manual review.

## Metadata-first command

Download the official train_mini.json.tar.gz annotation archive and save it locally under data/external/. Then run:

    python -m scripts.select_inat_species --annotations data/external/train_mini.json.tar.gz --output data/metadata/initial_30_species.csv --limit 30

The script does not download images or send data to GitHub. Generated CSVs and local archives are ignored by Git.

## Image acquisition decision

Do not download the 42 GB mini image archive automatically. First inspect and approve the 30-class manifest, confirm the applicable dataset terms, and decide whether local disk and network budgets are suitable. The later acquisition step should extract only approved class folders from a locally available archive and preserve source attribution and licence metadata.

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
