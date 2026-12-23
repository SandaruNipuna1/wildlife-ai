import csv

from scripts.review_classes import read_class_rows


def test_read_class_rows_groups_requested_classes(tmp_path):
    manifest = tmp_path / "splits.csv"
    with manifest.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=["image_path", "class_name", "split"])
        writer.writeheader()
        writer.writerow({"image_path": "raw/owl/a.jpg", "class_name": "owl", "split": "train"})
        writer.writerow({"image_path": "raw/fox/b.jpg", "class_name": "fox", "split": "test"})

    grouped = read_class_rows(manifest, ["owl", "fox"])
    assert len(grouped["owl"]) == 1
    assert grouped["fox"][0]["split"] == "test"
