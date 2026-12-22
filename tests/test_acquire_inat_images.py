import csv
import io
import tarfile

from PIL import Image

from scripts.acquire_inat_images import (
    build_image_targets,
    load_selected_species,
    stream_selected_images,
)


def _tiny_jpeg_bytes():
    buffer = io.BytesIO()
    Image.new("RGB", (8, 8), color="green").save(buffer, format="JPEG")
    return buffer.getvalue()


def test_load_selected_species(tmp_path):
    path = tmp_path / "species.csv"
    path.write_text(
        "category_id,species_name,image_count\n"
        "12,Panthera leo,1\n",
        encoding="utf-8",
    )
    selected = load_selected_species(path)
    assert selected[12]["class_dir"] == "Panthera_leo"
    assert selected[12]["expected_count"] == 1


def test_build_targets_uses_image_annotations_and_retains_attribution():
    dataset = {
        "images": [{
            "id": 100, "file_name": "train_mini/cat/example-uuid.jpg",
            "license": 2, "rights_holder": "Photographer", "date": "2020-01-01",
        }],
        "annotations": [{"image_id": 100, "category_id": 12}],
    }
    selected = {
        12: {
            "category_id": 12, "species_name": "Panthera leo",
            "class_dir": "Panthera_leo", "expected_count": 1,
        }
    }
    targets = build_image_targets(dataset, selected)
    assert targets["example-uuid"]["image_id"] == 100
    assert targets["example-uuid"]["license_code"] == 2
    assert targets["example-uuid"]["rights_holder"] == "Photographer"


def test_stream_extracts_only_requested_images(tmp_path):
    image_bytes = _tiny_jpeg_bytes()
    archive_buffer = io.BytesIO()
    with tarfile.open(fileobj=archive_buffer, mode="w:gz") as archive:
        for name, content in [
            ("train_mini/cat/unwanted.jpg", image_bytes),
            ("train_mini/cat/target-uuid.jpg", image_bytes),
        ]:
            info = tarfile.TarInfo(name=name)
            info.size = len(content)
            archive.addfile(info, io.BytesIO(content))
    archive_buffer.seek(0)

    targets = {
        "target-uuid": {
            "image_id": 100, "category_id": 12,
            "species_name": "Panthera leo", "class_dir": "Panthera_leo",
            "file_name": "train_mini/cat/target-uuid.jpg",
            "license_code": 2, "rights_holder": "Photographer",
            "observation_date": "2020-01-01",
        }
    }
    rows, found = stream_selected_images(archive_buffer, targets, tmp_path)
    assert found == {"target-uuid"}
    assert len(rows) == 1
    assert (tmp_path / "Panthera_leo" / "100_target-uuid.jpg").is_file()
    assert not (tmp_path / "Panthera_leo" / "unwanted.jpg").exists()
