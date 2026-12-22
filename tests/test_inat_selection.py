from scripts.select_inat_species import (
    _diverse_pick,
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


def test_selected_rows_keep_taxonomy_and_common_names():
    rows = rank_animal_species(sample_dataset())
    selected = select_balanced_species(rows, limit=6)
    assert all("order_name" in row and "family_name" in row for row in selected)
    assert all("common_name" in row for row in selected)
