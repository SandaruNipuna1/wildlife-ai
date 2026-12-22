from wildlife_ai.catalog import SPECIES, get_species, search_species


def test_catalog_contains_starter_species():
    assert len(SPECIES) >= 5


def test_get_species_is_case_insensitive():
    item = get_species("AFRICAN ELEPHANT")
    assert item is not None
    assert item["scientific_name"] == "Loxodonta africana"


def test_search_scientific_name():
    results = search_species("Panthera")
    assert len(results) == 2


def test_empty_search_returns_all_species():
    assert len(search_species("")) == len(SPECIES)


def test_search_matches_diet():
    results = search_species("herbivore")
    assert any(item["common_name"] == "African elephant" for item in results)
