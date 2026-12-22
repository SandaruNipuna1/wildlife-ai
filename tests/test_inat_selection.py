import json
import tarfile

from scripts.select_inat_species import load_inat_json, rank_animal_species, write_species_candidates


def sample_dataset():
    return {
        "categories": [
            {"id": 1, "name": "Panthera leo", "supercategory": "Animalia"},
            {"id": 2, "name": "Ailuropoda melanoleuca", "supercategory": "Animalia"},
            {"id": 3, "name": "Oak", "supercategory": "Plantae"},
        ],
        "annotations": [
            {"category_id": 1}, {"category_id": 1},
            {"category_id": 2}, {"category_id": 3},
        ],
    }


def test_rank_animal_species_excludes_non_animals_and_sorts_by_count():
    rows = rank_animal_species(sample_dataset())
    assert [row["species_name"] for row in rows] == ["Panthera leo", "Ailuropoda melanoleuca"]
    assert rows[0]["image_count"] == 2


def test_write_species_candidates_limits_and_writes_csv(tmp_path):
    output = tmp_path / "species.csv"
    selected = write_species_candidates(rank_animal_species(sample_dataset()), output, 1)
    assert len(selected) == 1
    assert "Panthera leo" in output.read_text(encoding="utf-8")


def test_load_inat_json_from_tar_gz(tmp_path):
    source = tmp_path / "annotations.json"
    source.write_text(json.dumps(sample_dataset()), encoding="utf-8")
    archive_path = tmp_path / "annotations.tar.gz"
    with tarfile.open(archive_path, "w:gz") as archive:
        archive.add(source, arcname="train_mini.json")
    loaded = load_inat_json(archive_path)
    assert len(loaded["categories"]) == 3
