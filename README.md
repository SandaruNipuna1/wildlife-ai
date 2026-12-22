# 🐾 Wildlife AI

**An intelligent wildlife explorer** built with Python and Streamlit.

Wildlife AI is an educational portfolio project exploring animal image classification, wildlife knowledge retrieval, habitat information, and conservation context.

> **Project status:** Initial Streamlit application scaffold. The image-identification page currently uses an explicitly labelled placeholder response. It is not a trained classifier.

## Current features

- Streamlit application with Home, Identify, Explorer, and About pages
- Image upload interface for JPG, PNG, and WEBP
- Starter wildlife catalogue with common and scientific names
- Search across animal names, habitats, and diets
- Modular classifier interface ready for PyTorch integration
- Basic automated tests

## Run locally

Python 3.10 or newer is recommended.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Open the local URL printed by Streamlit (usually http://localhost:8501).

## Dataset research and inspection

Read [docs/dataset_strategy.md](docs/dataset_strategy.md) before choosing or downloading image data. Keep raw images outside Git.

For an ImageFolder-style dataset under `data/raw/<class_name>/`, run:

```bash
python -m scripts.inspect_dataset --data-dir data/raw
```

The utility writes class counts, image dimensions, and corrupt-image details under `reports/data_audit/`.

## Run tests

```bash
pytest
```

## Repository structure

```text
wildlife-ai/
├── app.py
├── wildlife_ai/
│   ├── __init__.py
│   ├── catalog.py
│   └── classifier.py
├── tests/
│   └── test_catalog.py
├── requirements.txt
├── .gitignore
└── README.md
```

## Roadmap

1. Build the application foundation and Streamlit interface
2. Select a legally usable, well-documented wildlife image dataset
3. Explore image quality, class balance, and data leakage
4. Train and evaluate a transfer-learning classifier with PyTorch
5. Add top-k predictions, confidence calibration, and model limitations
6. Expand the species catalogue with traceable sources and update dates
7. Add habitat maps and conservation data
8. Explore object detection for multiple animals in an image
9. Add an optional wildlife question-answering assistant
10. Test, document, and deploy the application

## Responsible use

- Model predictions may be wrong, especially for similar species, low-quality photographs, juvenile animals, and classes outside the training dataset.
- Do not use the application as the sole basis for wildlife management, conservation decisions, or handling an animal.
- Avoid publishing precise locations of threatened wildlife.
- Conservation statuses and species facts must be verified against authoritative sources. Each expanded record should include a source and date checked.

## License

This project is released under the MIT License. See [LICENSE](LICENSE).
