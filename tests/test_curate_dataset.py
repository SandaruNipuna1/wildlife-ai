import csv

import pytest

from scripts.curate_dataset import apply_review, initialise_review


def write_rows(path, rows, fields):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def test_initialise_review_preserves_existing_decisions(tmp_path):
    manifest = tmp_path / "splits.csv"
    review = tmp_path / "review.csv"
    write_rows(manifest, [
        {"image_path": "data/raw/owl/1.jpg", "class_name": "owl", "split": "train"},
        {"image_path": "data/raw/fox/1.jpg", "class_name": "fox", "split": "train"},
    ], ["image_path", "class_name", "split"])
    write_rows(review, [
        {"image_path": "data/raw/owl/1.jpg", "class_name": "owl", "split": "train", "status": "keep", "notes": "clear"},
    ], ["image_path", "class_name", "split", "status", "notes"])

    rows = initialise_review(manifest, review, ["owl"])
    assert rows[0]["status"] == "keep"
    assert rows[0]["notes"] == "clear"


def test_apply_review_requires_all_target_images_reviewed(tmp_path):
    manifest = tmp_path / "splits.csv"
    review = tmp_path / "review.csv"
    rows = [
        {"image_path": f"data/raw/owl/{split}.jpg", "class_name": "owl", "split": split}
        for split in ("train", "val", "test")
    ]
    write_rows(manifest, rows, ["image_path", "class_name", "split"])
    review_rows = [
        {**row, "status": "pending", "notes": ""}
        for row in rows
    ]
    write_rows(review, review_rows, ["image_path", "class_name", "split", "status", "notes"])

    with pytest.raises(ValueError, match="still pending"):
        apply_review(manifest, review, tmp_path / "curated.csv")


def test_apply_review_keeps_only_keep_and_preserves_splits(tmp_path):
    manifest = tmp_path / "splits.csv"
    review = tmp_path / "review.csv"
    rows = [
        {"image_path": f"data/raw/owl/{split}.jpg", "class_name": "owl", "split": split}
        for split in ("train", "val", "test")
    ]
    write_rows(manifest, rows, ["image_path", "class_name", "split"])
    review_rows = [
        {**rows[0], "status": "keep", "notes": ""},
        {**rows[1], "status": "exclude", "notes": "not identifiable"},
        {**rows[2], "status": "uncertain", "notes": "unclear"},
    ]
    write_rows(review, review_rows, ["image_path", "class_name", "split", "status", "notes"])

    with pytest.raises(ValueError, match="no val images"):
        apply_review(manifest, review, tmp_path / "curated.csv")
