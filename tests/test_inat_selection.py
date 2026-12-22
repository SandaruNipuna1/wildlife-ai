from scripts.select_inat_species import (
    _diverse_pick,
    _diverse_pick_by_subgroup,
    rank_animal_species,
    select_balanced_species,
)


def sample_dataset():
    categories = []
    annotations = []
    next_id = 1
    for group, taxon_class, entries in [
        ("Mammals", "Mammalia", [
            ("Panthera leo", "Carnivora", "Felidae", "Lion"),
            ("Ailuropoda melanoleuca", "Carnivora", "Ursidae", "Giant panda"),
            ("Loxodonta africana", "Proboscidea", "Elephantidae", "African elephant"),
        ]),
        ("Birds", "Aves", [
            ("Aquila chrysaetos", "Accipitriformes", "Accipitridae", "Golden eagle"),
            ("Corvus corax", "Passeriformes", "Corvidae", "Common raven"),
        ]),
        ("Reptiles", "Reptilia", [
            ("Iguana iguana", "Squamata", "Iguanidae", "Green iguana"),
        ]),
        ("Amphibians", "Amphibia", [
            ("Rana temporaria", "Anura", "Ranidae", "Common frog"),
        ]),
        ("Ray-finned Fishes", "Actinopterygii", [
            ("Danio rerio", "Cypriniformes", "Danionidae", "Zebrafish"),
        ]),
        ("Animalia", "Cephalopoda", [
            ("Octopus vulgaris", "Octopoda", "Octopodidae", "Common octopus"),
        ]),
        ("Animalia", "Chondrichthyes", [
            ("Aetobatus narinari", "Myliobatiformes", "Aetobatidae", "Spotted eagle ray"),
        ]),
        ("Plantae", "Magnoliopsida", [
            ("Quercus robur", "Fagales", "Fagaceae", "English oak"),
        ]),
    ]:
        for name, order, family, common in entries:
            categories.append({
                "id": next_id, "name": name, "common_name": common,
                "supercategory": group, "class": taxon_class,
                "order": order, "family": family,
            })
            annotations.append({"category_id": next_id})
            next_id += 1
    return {"categories": categories, "annotations": annotations}


def test_rank_animal_species_excludes_plants_and_keeps_catchall_taxonomy():
    rows = rank_animal_species(sample_dataset())
    names = {row["species_name"] for row in rows}
    assert "Quercus robur" not in names
    assert "Octopus vulgaris" in names
    assert "Aetobatus narinari" in names
    groups = {row["species_name"]: row["selection_group"] for row in rows}
    assert groups["Aetobatus narinari"] == "Fishes"
    assert groups["Octopus vulgaris"] == "Invertebrates"


def test_selection_prefers_distinct_families():
    rows = rank_animal_species(sample_dataset())
    selected = select_balanced_species(rows, limit=6)
    assert len(selected) == 6
    assert len({row["category_id"] for row in selected}) == 6

    mammals = [row for row in rows if row["selection_group"] == "Mammals"]
    diverse_mammals = _diverse_pick(mammals, target=3)
    assert len({row["family_name"] for row in diverse_mammals}) == 3


def test_fish_subgroups_include_cartilaginous_fish_when_available():
    rows = rank_animal_species(sample_dataset())
    fish = [row for row in rows if row["selection_group"] == "Fishes"]
    selected = _diverse_pick_by_subgroup(fish, target=2)
    assert {row["diversity_group"] for row in selected} == {
        "Cartilaginous fishes", "Ray-finned fishes"
    }


def test_invertebrate_subgroups_are_covered_before_repeats():
    candidates = [
        {"category_id": 1, "species_name": "Butterfly A", "common_name": "Butterfly A",
         "family_name": "F1", "order_name": "O1", "diversity_group": "Insects"},
        {"category_id": 2, "species_name": "Spider A", "common_name": "Spider A",
         "family_name": "F2", "order_name": "O2", "diversity_group": "Arachnids"},
        {"category_id": 3, "species_name": "Octopus A", "common_name": "Octopus A",
         "family_name": "F3", "order_name": "O3", "diversity_group": "Mollusks"},
        {"category_id": 4, "species_name": "Butterfly B", "common_name": "Butterfly B",
         "family_name": "F4", "order_name": "O4", "diversity_group": "Insects"},
    ]
    selected = _diverse_pick_by_subgroup(candidates, target=3)
    assert {row["diversity_group"] for row in selected} == {
        "Insects", "Arachnids", "Mollusks"
    }


def test_selected_rows_keep_taxonomy_and_common_names():
    rows = rank_animal_species(sample_dataset())
    selected = select_balanced_species(rows, limit=6)
    assert all("order_name" in row and "family_name" in row for row in selected)
    assert all("common_name" in row for row in selected)
    assert all("diversity_group" in row for row in selected)
