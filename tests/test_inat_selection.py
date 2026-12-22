from scripts.select_inat_species import rank_animal_species, select_balanced_species


def sample_dataset():
    categories = []
    annotations = []
    next_id = 1
    for group, names in {
        "Mammals": ["Panthera leo", "Ailuropoda melanoleuca"],
        "Birds": ["Aquila chrysaetos", "Corvus corax"],
        "Reptiles": ["Iguana iguana"],
        "Amphibians": ["Rana temporaria"],
        "Ray-finned fishes": ["Danio rerio"],
        "Mollusks": ["Octopus vulgaris"],
        "Insects": ["Danaus plexippus"],
        "Arachnids": ["Araneus diadematus"],
        "Animalia": ["Actinia equina"],
        "Plantae": ["Quercus robur"],
        "Fungi": ["Amanita muscaria"],
    }.items():
        for name in names:
            categories.append({"id": next_id, "name": name, "supercategory": group})
            annotations.append({"category_id": next_id})
            next_id += 1
    return {"categories": categories, "annotations": annotations}


def test_rank_animal_species_includes_animal_groups_and_excludes_plants_fungi():
    rows = rank_animal_species(sample_dataset())
    groups = {row["supercategory"] for row in rows}
    assert "Mammals" in groups
    assert "Birds" in groups
    assert "Animalia" in groups
    assert "Plantae" not in groups
    assert "Fungi" not in groups


def test_select_balanced_species_respects_available_classes():
    rows = rank_animal_species(sample_dataset())
    selected = select_balanced_species(rows, limit=6)
    assert len(selected) == 6
    assert len({row["category_id"] for row in selected}) == 6
