from pathlib import Path

import pytest
from PIL import Image

from wildlife_ai.dataset import build_split_manifest, write_split_manifest


def make_tiny_dataset(root: Path):
    for class_name in ("fox", "owl"):
        class_dir = root / class_name
        class_dir.mkdir(parents=True)
        for index in range(10):
            image = Image.new("RGB", (16, 16), color=(index * 10, 20, 30))
            image.save(class_dir / f"{index}.jpg")


def test_split_manifest_is_reproducible(tmp_path):
    data_dir = tmp_path / "raw"
    make_tiny_dataset(data_dir)
    first = build_split_manifest(data_dir, seed=7)
    second = build_split_manifest(data_dir, seed=7)
    assert first == second


def test_each_class_has_all_splits(tmp_path):
    data_dir = tmp_path / "raw"
    make_tiny_dataset(data_dir)
    rows = build_split_manifest(data_dir)
    for class_name in ("fox", "owl"):
        splits = {row["split"] for row in rows if row["class_name"] == class_name}
        assert splits == {"train", "val", "test"}


def test_split_rejects_invalid_ratios(tmp_path):
    data_dir = tmp_path / "raw"
    make_tiny_dataset(data_dir)
    with pytest.raises(ValueError):
        build_split_manifest(data_dir, 0.8, 0.3, 0.1)


def test_manifest_writer_creates_csv(tmp_path):
    data_dir = tmp_path / "raw"
    make_tiny_dataset(data_dir)
    rows = build_split_manifest(data_dir)
    output = tmp_path / "processed" / "splits.csv"
    write_split_manifest(rows, output)
    assert output.exists()
    assert output.read_text(encoding="utf-8").startswith("image_path,class_name,split")
