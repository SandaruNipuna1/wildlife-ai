import csv

from PIL import Image

from scripts.review_predictions import read_rows


def test_read_rows_selects_only_test_split(tmp_path):
    manifest = tmp_path / "splits.csv"
    with manifest.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=["image_path", "class_name", "split"])
        writer.writeheader()
        writer.writerow({"image_path": "raw/owl/1.jpg", "class_name": "owl", "split": "test"})
        writer.writerow({"image_path": "raw/owl/2.jpg", "class_name": "owl", "split": "train"})

    rows = read_rows(manifest)
    assert len(rows) == 1
    assert rows[0]["split"] == "test"
