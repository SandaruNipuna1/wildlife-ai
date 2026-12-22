# 🐾 Wildlife AI

**An intelligent wildlife explorer** built with Python and Streamlit.

Wildlife AI is an educational portfolio project exploring animal image classification, wildlife knowledge retrieval, habitat information, and conservation context.

> **Project status:** Initial Streamlit application scaffold. The image identification page currently uses an explicitly labelled placeholder response. It is not a trained classifier.

## Current features

- Streamlit application with Home, Identify, Explorer, and About pages
- Image upload interface for JPG, PNG, and WEBP
- Starter wildlife catalogue with common and scientific names
- Search across animal names, habitats, and diets
- Modular classifier interface ready for PyTorch integration
- Dataset audit and reproducible train/validation/test split utilities
- iNaturalist 2021 Mini metadata selector for an initial 30 animal classes

## Run locally

Python 3.10 or newer is recommended.

    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    streamlit run app.py

## Dataset preparation

We selected **iNaturalist 2021 Mini** as the initial broad-coverage source and will start with **30 animal species**. Its image archive is about 42 GB, so the pipeline starts with the much smaller annotation archive. It ranks Animalia species and writes a 30-class candidate CSV without downloading photographs.

See data/metadata/README.md and docs/dataset_strategy.md before acquiring images. Do not commit raw images or dataset archives to Git.

After downloading the official mini annotation archive locally:

    python -m scripts.select_inat_species --annotations data/external/train_mini.json.tar.gz --output data/metadata/initial_30_species.csv --limit 30

For an ImageFolder-style dataset under data/raw/<class_name>/:

    python -m scripts.inspect_dataset --data-dir data/raw
    python -m scripts.create_split_manifest --data-dir data/raw
    pytest

## Repository structure

    wildlife-ai/
    ├── app.py
    ├── wildlife_ai/
    ├── scripts/
    ├── tests/
    ├── data/
    │   ├── metadata/
    │   └── README.md
    ├── docs/
    ├── models/
    ├── notebooks/
    └── requirements.txt

## Roadmap

1. Build the application foundation and Streamlit interface
2. Select and document 30 initial animal classes
3. Acquire permitted images while preserving attribution and licence metadata
4. Audit image quality, class balance, and data leakage
5. Train and evaluate a transfer-learning classifier with PyTorch
6. Add top-k predictions, confidence calibration, and model limitations
7. Expand the species catalogue with traceable sources and update dates
8. Add habitat maps, conservation data, and an optional wildlife assistant

## Responsible use

- Model predictions may be wrong, especially for similar species, low-quality photographs, juvenile animals, and classes outside the training dataset.
- Do not use the application as the sole basis for wildlife management, conservation decisions, or handling an animal.
- Avoid publishing precise locations of threatened wildlife.
- Verify conservation statuses and species facts against authoritative sources.

## License

This project is released under the MIT License. See LICENSE.
