# 🐾 Wildlife AI

**An intelligent wildlife explorer** built with Python, Streamlit and PyTorch.

Wildlife AI combines a wildlife field-guide interface with an experimental image classifier trained on a small, balanced iNaturalist dataset. It is an educational portfolio project, not a professional species-identification or conservation system.

## Application features

- Home dashboard with project and model benchmark information
- Wildlife image upload and EfficientNet-B0 top-three predictions
- Low-score uncertainty warning (a heuristic, not validated unknown-species detection)
- Searchable starter species catalogue
- Search by common name, scientific name, habitat and diet
- Animal-group filtering
- Model methodology, evaluation results, supported checkpoint class list and limitations page
- CPU, Apple Silicon MPS and CUDA inference support
- Automated tests and GitHub Actions CI

## Current model benchmark

The first dataset contains 1,500 iNaturalist photos across 30 species (50 per class). The split is 1,050 training, 210 validation and 240 test images.

| Metric | Experiment 01 | Experiment 02 |
|---|---:|---:|
| Test accuracy | 82.50% | 82.92% |
| Macro precision | 84.38% | 84.60% |
| Macro recall | 82.50% | 82.92% |
| Macro F1 | 82.46% | 82.54% |
| Correct test images | 198 / 240 | 199 / 240 |

Experiment 02 is a very small improvement: one additional correct test prediction. The test set contains only eight images per class, so these results are preliminary and should not be generalized to all wildlife photographs. Keep the test set independent of repeated model tuning.

## Quick start

Python 3.12 is recommended.

```bash
git clone https://github.com/SandaruNipuna1/wildlife-ai.git
cd wildlife-ai
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
streamlit run app.py
```

The catalogue and application interface work without the ML dependencies or a trained checkpoint. Image identification requires the optional ML environment and a local checkpoint.

## Train the model

Create the ML environment:

```bash
python3.12 -m venv .venv-ml
source .venv-ml/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-ml.txt
```

Train the baseline:

```bash
python -m scripts.train
```

Train Experiment 02 separately:

```bash
python -m scripts.train --experiment-02 --epochs 15 --batch-size 8 --patience 5 --output models/wildlife_efficientnet_b0_exp02.pth
```

The app automatically offers Experiment 02 when its checkpoint exists, otherwise it falls back to the baseline checkpoint. Model files are intentionally excluded from Git; train locally or provide a separately managed model artifact.

## Dataset and licences

The initial dataset was acquired from iNaturalist Open Data. The acquisition workflow accepts CC0 and CC BY photographs and stores attribution metadata. CC BY images require attribution. Review the individual source licences before redistribution. Raw photos, local manifests and trained weights are excluded from Git.

See:
- `data/metadata/README.md`
- `docs/dataset_strategy.md`

## Evaluation and review

```bash
python -m scripts.evaluate --checkpoint models/wildlife_efficientnet_b0_exp02.pth --split test
python -m scripts.analyze_errors --checkpoint models/wildlife_efficientnet_b0_exp02.pth --metrics models/wildlife_efficientnet_b0_exp02.metrics.json
python -m scripts.review_predictions --checkpoint models/wildlife_efficientnet_b0_exp02.pth --output-dir reports/model_review_exp02
python -m pytest
```

The review script exports per-image predictions and contact sheets of errors. Do not automatically delete hard examples or change test labels solely because a model misclassified them.

## Deploy to Streamlit Community Cloud

1. Push the repository to GitHub.
2. Open Streamlit Community Cloud and create an app from this repository.
3. Set the main file path to `app.py`.
4. Deploy using `requirements.txt`.
5. Add a model checkpoint through a supported external artifact/storage process if cloud inference is required.

The lightweight deployment intentionally does not install PyTorch by default. The catalogue and other app pages remain usable without a model checkpoint. Do not commit large model weights or the private/local image dataset to the repository.

## Known limitations

- The classifier is closed-set and only predicts among 30 training classes.
- The starter knowledge catalogue contains five manually curated records, not all 30 classifier classes.
- The low-confidence threshold is a simple heuristic, not a validated out-of-distribution detector.
- Confidence scores are not calibrated probabilities.
- Similar species, backgrounds, image quality and photographer/source bias can affect predictions.
- The held-out test set is small; each class has eight test examples.
- Conservation status and other species facts should be checked against current authoritative sources before practical use.

## Responsible use

Do not use this prototype as the sole basis for wildlife management, conservation decisions, veterinary care or handling an animal. Avoid publishing precise locations of threatened wildlife. Verify important identifications and facts with qualified sources.

## Tests

```bash
python -m pytest
```

## License

MIT. See [LICENSE](LICENSE).
