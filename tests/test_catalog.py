from wildlife_ai.catalog import SPECIES, get_species, search_species


def test_catalog_contains_starter_species():
    assert len(SPECIES) >= 5


def test_get_species_is_case_insensitive():
    item = get_species("AFRICAN ELEPHANT")
    assert item is not None
    assert item["scientific_name"] == "Loxodonta africana"


def test_get_species_accepts_model_scientific_class_label():
    item = get_species("Loxodonta_africana")
    assert item is not None
    assert item["common_name"] == "African elephant"


def test_get_species_returns_none_for_invalid_input():
    assert get_species("not a real species") is None
    assert get_species(None) is None


def test_search_scientific_name():
    results = search_species("Panthera")
    assert len(results) == 2


def test_empty_search_returns_all_species():
    assert len(search_species("")) == len(SPECIES)


def test_search_matches_diet():
    results = search_species("herbivore")
    assert any(item["common_name"] == "African elephant" for item in results)


def test_search_matches_animal_group():
    results = search_species("birds")
    assert [item["common_name"] for item in results] == ["Emperor penguin"]


def test_search_normalizes_model_style_underscores():
    results = search_species("Loxodonta_africana")
    assert len(results) == 1
