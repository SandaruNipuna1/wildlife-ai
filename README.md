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
- Taxonomically balanced iNaturalist species selection and licensed-photo acquisition workflow
- Metadata-only final manifest builder for 30 classes and 1,500 eligible photo candidates

## Run locally

    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    streamlit run app.py

## Dataset preparation

The first dataset experiment targets 30 animal species with a balanced group distribution: 8 mammals, 7 birds, 5 reptiles, 3 amphibians, 4 fishes, and 3 invertebrates. Read `data/metadata/README.md` and `docs/dataset_strategy.md` before acquiring photos.

The selection workflow uses the iNaturalist 2021 Mini annotation archive for taxonomy metadata, then checks photo availability through the iNaturalist API and Open Data bucket. It does not require downloading the 42 GB image archive.

After generating the original and reserve species lists and their metadata-only manifests, build the final reviewed selection:

    python -m scripts.build_final_manifest

This creates `data/metadata/final_30_species.csv` and `data/metadata/final_inat_api_manifest.csv`. It does not download photos. Review the manifest and licensing metadata before downloading:

    python -m scripts.acquire_inat_api --species-csv data/metadata/final_30_species.csv --manifest-output data/metadata/final_inat_api_manifest.csv --download

Do not commit raw photos or dataset archives to Git. Preserve attribution for CC BY images.

## Run tests

    python -m pytest

## Roadmap

1. Finalize and document the 30 animal classes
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
