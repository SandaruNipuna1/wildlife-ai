import unittest

from scripts.build_final_manifest import build_final_manifests, REPLACEMENTS


GROUPS = {
    "Mammals": 8, "Birds": 7, "Reptiles": 5,
    "Amphibians": 3, "Fishes": 4, "Invertebrates": 3,
}
OLD_GROUPS = {
    "Acinonyx jubatus": "Mammals",
    "Ceratotherium simum": "Mammals",
    "Acanthis cabaret": "Birds",
    "Accipiter badius": "Birds",
    "Abaeis nicippe": "Invertebrates",
}
NEW_GROUPS = {
    "Antilocapra americana": "Mammals",
    "Balaenoptera acutorostrata": "Mammals",
    "Acanthisitta chloris": "Birds",
    "Acanthiza chrysorrhoa": "Birds",
    "Acanalonia bivittata": "Invertebrates",
}


def species_row(name, group):
    return {
        "species_name": name, "common_name": name,
        "selection_group": group, "image_count": "50",
    }


def photo_row(name, index):
    return {
        "category_id": "1", "species_name": name, "common_name": name,
        "photo_id": "{}-photo-{}".format(name, index),
        "observation_id": "{}-observation-{}".format(name, index),
        "observation_url": "https://example.org/observations/{}".format(index),
        "image_url": "https://inaturalist-open-data.s3.amazonaws.com/sample/medium.jpg",
        "license_code": "cc0", "attribution": "", "observer_login": "",
        "observed_on": "2026-01-01",
    }


class BuildFinalManifestTests(unittest.TestCase):
    def fixtures(self):
        originals = []
        for group, target in GROUPS.items():
            replacement_count = sum(1 for value in OLD_GROUPS.values() if value == group)
            complete_count = target - replacement_count
            for i in range(complete_count):
                originals.append(species_row("{}_complete_{}".format(group, i), group))
        originals.extend(species_row(name, group) for name, group in OLD_GROUPS.items())
        reserves = [species_row(name, group) for name, group in NEW_GROUPS.items()]

        original_manifest = []
        for item in originals:
            name = item["species_name"]
            count = 50
            if name == "Acinonyx jubatus":
                count = 6
            elif name == "Ceratotherium simum":
                count = 9
            elif name in {"Acanthis cabaret", "Accipiter badius", "Abaeis nicippe"}:
                count = 0
            original_manifest.extend(photo_row(name, i) for i in range(count))

        reserve_manifest = [
            photo_row(item["species_name"], i)
            for item in reserves for i in range(50)
        ]
        return originals, original_manifest, reserves, reserve_manifest

    def test_builds_1500_rows_and_preserves_group_balance(self):
        species, manifest = build_final_manifests(*self.fixtures())
        self.assertEqual(len(species), 30)
        self.assertEqual(len(manifest), 1500)
        self.assertEqual(
            {group: sum(row["selection_group"] == group for row in species) for group in GROUPS},
            GROUPS,
        )
        self.assertFalse(set(REPLACEMENTS).intersection(row["species_name"] for row in species))

    def test_rejects_replacement_with_too_few_photos(self):
        args = list(self.fixtures())
        args[3] = [
            row for row in args[3]
            if row["species_name"] != "Antilocapra americana" or not row["photo_id"].endswith("-49")
        ]
        with self.assertRaisesRegex(ValueError, "not have enough eligible photos"):
            build_final_manifests(*args)

    def test_rejects_duplicate_observation_ids(self):
        args = list(self.fixtures())
        args[3][1]["observation_id"] = args[3][0]["observation_id"]
        with self.assertRaisesRegex(ValueError, "Duplicate observation IDs"):
            build_final_manifests(*args)

    def test_rejects_non_open_license(self):
        args = list(self.fixtures())
        args[3][0]["license_code"] = "all-rights-reserved"
        with self.assertRaisesRegex(ValueError, "outside CC0 / CC BY"):
            build_final_manifests(*args)


if __name__ == "__main__":
    unittest.main()
