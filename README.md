# 🐾 Wildlife AI

**An intelligent wildlife explorer** built with Python and Streamlit.

Wildlife AI is an educational portfolio project exploring animal image classification, wildlife knowledge retrieval, habitat information, and conservation context.

> **Project status:** Dataset acquisition and initial audit are complete. The image-identification interface supports loading a trained EfficientNet-B0 checkpoint; a checkpoint must be trained locally before real predictions are available.

## Current features

- Streamlit application with Home, Identify, Explorer, and About pages
- Image upload interface for JPG, PNG, and WEBP
- Starter wildlife catalogue with common and scientific names
- Search across animal names, habitats, and diets
- Dataset audit and reproducible train/validation/test split utilities
- Taxonomically balanced iNaturalist species selection and licensed-photo acquisition workflow
- EfficientNet-B0 transfer-learning training and evaluation pipeline
- Apple Silicon MPS, CUDA, and CPU device selection

## Run the application

Create and activate the lightweight application environment:

    python3 -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt
    streamlit run app.py

The application reports that the model is unavailable until a trained checkpoint exists at models/wildlife_efficientnet_b0.pth.

## Dataset preparation

The first dataset experiment contains 30 animal species with a balanced group distribution: 8 mammals, 7 birds, 5 reptiles, 3 amphibians, 4 fishes, and 3 invertebrates.

The selected image dataset contains 1,500 iNaturalist photos: 50 per species. The acquisition workflow accepts CC0 and CC BY photos and preserves attribution metadata. CC BY requires attribution. Review each photo licence before reuse or redistribution.

Raw photos, processed manifests, metadata exports, and trained model weights are intentionally excluded from Git. Follow data/metadata/README.md and docs/dataset_strategy.md for the acquisition workflow.

Audit images and create the split manifest:

    python -m scripts.inspect_dataset --data-dir data/raw
    python -m scripts.create_split_manifest --data-dir data/raw

The current split contains 1,050 training, 210 validation, and 240 test images, with 35/7/8 images per class.

## Train the classifier

Use the separate Python 3.12 ML environment:

    python3.12 -m venv .venv-ml
    source .venv-ml/bin/activate
    python -m pip install --upgrade pip
    python -m pip install -r requirements-ml.txt

Run training from the repository root:

    python -m scripts.train

Useful options:

    python -m scripts.train --epochs 20 --batch-size 16
    python -m scripts.train --device mps
    python -m scripts.train --no-pretrained

By default, training uses ImageNet-pretrained EfficientNet-B0 weights, 224×224 inputs, AdamW, validation-based early stopping, and the best validation-accuracy checkpoint. Torchvision downloads the pretrained weights on the first run. Use --no-pretrained to avoid that download.

Training writes:

- models/wildlife_efficientnet_b0.pth — checkpoint used by the app
- models/wildlife_efficientnet_b0.metrics.json — epoch history and test metrics

These files are local and ignored by Git. Keep the checkpoint and metrics with the dataset version used to train them.

## Evaluation and limitations

The training script reports accuracy, macro precision, macro recall, macro F1, and a confusion matrix on the held-out test split. Do not treat a good score on this small first dataset as proof of broad real-world species recognition. There are only 50 images per class, so visual duplicates and photographer/source bias should be reviewed before making strong claims.


## Experiment tracking

The original baseline run on the current 1,500-image dataset achieved **82.50% test accuracy** and **82.46% macro F1** (240 held-out test images). This is an initial benchmark, not evidence of general wildlife recognition: each class has only eight test images, and the dataset is limited to 30 supported species.

A separate Experiment 02 configuration is available. It applies stronger augmentation, label smoothing during training, and half the requested learning rate while writing to a separate checkpoint so the baseline is preserved:

    python -m scripts.train --experiment-02 --epochs 15 --batch-size 8 --patience 5 --output models/wildlife_efficientnet_b0_exp02.pth

Its metrics are written to `models/wildlife_efficientnet_b0_exp02.metrics.json`. Compare validation accuracy and macro F1 to select a candidate; use the held-out test set for final comparison only. Do not repeatedly tune against test results.

For a fair comparison, validation and test losses use standard cross-entropy even when Experiment 02 uses label smoothing for training.

## Run tests

    python -m pytest

## Roadmap

1. Visually review image quality, labels, and near-duplicates
2. Train and evaluate the baseline EfficientNet-B0 classifier
3. Inspect per-class errors and improve the dataset
4. Add top-k predictions and confidence calibration
5. Expand the species catalogue with verified sources and conservation context
6. Explore object detection and geographic wildlife exploration

## Responsible use

- Model predictions may be wrong, especially for similar species, low-quality photographs, juvenile animals, and classes outside the training dataset.
- Do not use the application as the sole basis for wildlife management, conservation decisions, or handling an animal.
- Avoid publishing precise locations of threatened wildlife.
- Verify conservation statuses and species facts against authoritative sources.

## License

This project is released under the MIT License. See LICENSE.
