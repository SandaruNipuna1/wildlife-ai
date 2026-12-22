# Dataset strategy

## Goal

Build a reproducible, legally responsible image-classification dataset for a global wildlife explorer. We will begin with a manageable pilot, validate the training pipeline, and expand only after the data and evaluation process is reliable.

## Candidate sources

### 1. iNaturalist 2021 — preferred broad-coverage source

- Official competition page: https://github.com/visipedia/inat_comp/tree/master/2021
- Dataset documentation: https://www.tensorflow.org/datasets/catalog/i_naturalist2021
- The 2021 release covers 10,000 species. The full training split contains approximately 2.7 million images; the mini training split contains approximately 500,000 images across the same 10,000 species.
- This is broad and diverse, but the full dataset is far too large for our first local experiment. We should select a documented subset after inspecting the available metadata and image-level licensing.
- Do not assume that every photograph has identical reuse permissions. Preserve attribution and licence metadata, check the applicable terms, and do not redistribute source images through this repository.

### 2. CUB-200-2011 — optional fine-grained bird benchmark

- Official dataset page: https://www.vision.caltech.edu/datasets/cub_200_2011/
- Paper and record: https://authors.library.caltech.edu/records/cvm3y-5hh21
- Contains 11,788 images across 200 bird species, with bounding boxes, part locations, and attribute annotations.
- The official page states that image use is restricted to non-commercial research and educational purposes because the dataset maintainers do not own the image copyrights.
- This is useful for a bird-specific benchmark, not a complete global wildlife dataset.

## Recommended project approach

1. Start with a small, documented subset of iNaturalist or another source whose image licences are suitable for the intended use.
2. Keep source images outside Git under `data/raw/`.
3. Keep metadata, class mappings, split manifests, and audit reports reproducible.
4. Split data by image identity and, where metadata permits, by observation or photographer to reduce near-duplicate leakage.
5. Preserve a held-out test set. Do not use it to tune training decisions.
6. Record source URL, access date, dataset version, licence, attribution, and any filtering applied.
7. Evaluate class imbalance and per-class metrics; overall accuracy alone is insufficient.

## Local folder format

The first inspection utility expects:

```text
data/
└── raw/
    ├── african_elephant/
    │   ├── image_001.jpg
    │   └── image_002.jpg
    ├── bengal_tiger/
    │   └── image_003.jpg
    └── giant_panda/
        └── image_004.jpg
```

Use stable, filesystem-safe class directory names. A later data-preparation step will create train, validation, and test manifests without changing the original files.

## Inspect a local dataset

After placing permitted images in the folder structure:

```bash
python -m scripts.inspect_dataset --data-dir data/raw
```

The script writes JSON and CSV summaries under `reports/data_audit/`. These reports are generated locally and should be reviewed before committing. Do not commit private, restricted, or unnecessarily identifying metadata.

## Important limitation

A dataset's availability does not automatically grant permission to redistribute its images or use them commercially. Review the dataset terms and image-level licences before downloading, training, deploying, or sharing derived assets.
