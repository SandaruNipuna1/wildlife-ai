"""Starter species catalogue.

Records are intentionally small and illustrative. Expand only with verified,
licensed, and attributed sources before using the information as a reference.
"""

SPECIES = [
    {
        "common_name": "African elephant",
        "group": "Mammals",
        "scientific_name": "Loxodonta africana",
        "habitat": "Savannas, forests, and wetlands of sub-Saharan Africa",
        "diet": "Herbivore",
        "status": "Endangered",
        "description": "A large, highly social herbivorous mammal recognized by its trunk and large ears.",
    },
    {
        "common_name": "Bengal tiger",
        "group": "Mammals",
        "scientific_name": "Panthera tigris tigris",
        "habitat": "Forests, grasslands, and mangrove landscapes in South Asia",
        "diet": "Carnivore",
        "status": "Endangered",
        "description": "A striped big cat and apex predator found across parts of the Indian subcontinent.",
    },
    {
        "common_name": "Giant panda",
        "group": "Mammals",
        "scientific_name": "Ailuropoda melanoleuca",
        "habitat": "Temperate mountain forests in central China",
        "diet": "Primarily bamboo",
        "status": "Vulnerable",
        "description": "A bear species known for its black-and-white coat and bamboo-heavy diet.",
    },
    {
        "common_name": "Sri Lankan leopard",
        "group": "Mammals",
        "scientific_name": "Panthera pardus kotiya",
        "habitat": "Forests, scrublands, and other habitats across Sri Lanka",
        "diet": "Carnivore",
        "status": "Vulnerable",
        "description": "A leopard subspecies native to Sri Lanka and an important island apex predator.",
    },
    {
        "common_name": "Emperor penguin",
        "group": "Birds",
        "scientific_name": "Aptenodytes forsteri",
        "habitat": "Antarctic sea ice and surrounding Southern Ocean",
        "diet": "Fish, squid, and krill",
        "status": "Near Threatened",
        "description": "The tallest and heaviest living penguin, adapted to the extreme Antarctic environment.",
    },
]


def get_species(name: str):
    """Find a species by its common name, case-insensitively."""
    normalized = name.strip().casefold()
    return next(
        (item for item in SPECIES if normalized in {item["common_name"].casefold(), item["scientific_name"].casefold()}),
        None,
    )


def search_species(query: str = ""):
    """Search common names, scientific names, habitats, and diets."""
    normalized = query.strip().casefold()
    if not normalized:
        return SPECIES.copy()

    return [
        item
        for item in SPECIES
        if normalized in item["common_name"].casefold()
        or normalized in item["scientific_name"].casefold()
        or normalized in item["habitat"].casefold()
        or normalized in item["diet"].casefold()
    ]
