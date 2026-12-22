# 🐾 Wildlife AI

**An intelligent wildlife explorer** built with Python and Streamlit.

Wildlife AI is an educational portfolio project exploring animal image classification, wildlife knowledge retrieval, habitat information, and conservation context.

> **Project status:** Initial Streamlit application scaffold. The image identification page currently uses an explicitly labelled placeholder response. It is not a trained classifier.

## Current features

- Streamlit application with Home, Identify, Explorer, and About pages
- Image upload interface for JPG, PNG, and WEBP
- Starter wildlife catalogue with common and scientific names
- Search across animal names, habitats, and diets
- Dataset audit and reproducible train/validation/test split utilities
- Taxonomically balanced iNaturalist 2021 Mini selector for 30 animal classes

## Run locally

    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    streamlit run app.py

## Dataset preparation

We selected iNaturalist 2021 Mini as the initial broad-coverage source. The image archive is about 42 GB, so the pipeline starts with the much smaller annotation archive.

The species selector includes all animal supercategories while excluding plants and fungi. It applies provisional targets across mammals, birds, reptiles, amphibians, fish, and invertebrates. Read data/metadata/README.md and docs/dataset_strategy.md before acquiring images.

After downloading the official annotation archive locally:

    python -m scripts.select_inat_species --annotations data/external/train_mini.json.tar.gz --output data/metadata/initial_30_species.csv --limit 30

For an ImageFolder-style dataset under data/raw/<class_name>/:

    python -m scripts.inspect_dataset --data-dir data/raw
    python -m scripts.create_split_manifest --data-dir data/raw
    pytest

Do not commit raw images or dataset archives to Git.

## Roadmap

1. Select and document 30 initial animal classes
2. Acquire permitted images while preserving attribution and licence metadata
3. Audit image quality, class balance, and data leakage
4. Train and evaluate a transfer-learning classifier with PyTorch
5. Add top-k predictions, confidence calibration, and model limitations
6. Expand the species catalogue and add conservation context

## Responsible use

- Model predictions may be wrong, especially for similar species, low-quality photographs, juvenile animals, and classes outside the training dataset.
- Do not use the application as the sole basis for wildlife management, conservation decisions, or handling an animal.
- Avoid publishing precise locations of threatened wildlife.
- Verify conservation statuses and species facts against authoritative sources.

## License

This project is released under the MIT License. See LICENSE.
