import io

from PIL import Image

from scripts.acquire_inat_api import (
    extract_observation_candidates,
    is_valid_image,
    load_selected_species,
    medium_open_data_url,
    safe_class_dir,
)


def test_load_selected_species_and_override(tmp_path):
    path = tmp_path / "species.csv"
    path.write_text(
        "category_id,species_name,common_name,image_count\n"
        "12,Panthera leo,Lion,50\n",
        encoding="utf-8",
    )
    selected = load_selected_species(path)
    assert selected[0]["target_count"] == 50
    assert selected[0]["class_dir"] == "Panthera_leo"
    assert load_selected_species(path, 10)[0]["target_count"] == 10


def test_safe_class_dir():
    assert safe_class_dir("Panthera leo") == "Panthera_leo"


def test_medium_url_only_accepts_open_data_host():
    photo = {
        "url": "https://inaturalist-open-data.s3.amazonaws.com/photos/123/square.jpg"
    }
    assert medium_open_data_url(photo) == (
        "https://inaturalist-open-data.s3.amazonaws.com/photos/123/medium.jpg"
    )
    assert medium_open_data_url({
        "url": "https://static.inaturalist.org/photos/123/square.jpg"
    }) is None


def test_candidates_keep_only_cc0_ccby_and_one_per_observation():
    species = {
        "category_id": "12", "species_name": "Panthera leo",
        "common_name": "Lion",
    }
    observations = [
        {
            "id": 1, "taxon": {"name": "Panthera leo"},
            "uri": "https://www.inaturalist.org/observations/1",
            "user": {"login": "observer"},
            "observed_on": "2024-01-01",
            "photos": [
                {
                    "id": 10, "license_code": "cc-by-nc",
                    "url": "https://inaturalist-open-data.s3.amazonaws.com/photos/10/square.jpg",
                },
                {
                    "id": 11, "license_code": "cc-by",
                    "url": "https://inaturalist-open-data.s3.amazonaws.com/photos/11/square.jpg",
                    "attribution": "© observer (CC BY)",
                },
                {
                    "id": 12, "license_code": "cc0",
                    "url": "https://inaturalist-open-data.s3.amazonaws.com/photos/12/square.jpg",
                },
            ],
        },
        {
            "id": 2, "taxon": {"name": "Panthera leo"},
            "photos": [{
                "id": 11, "license_code": "cc0",
                "url": "https://inaturalist-open-data.s3.amazonaws.com/photos/11/square.jpg",
            }],
        },
        {
            "id": 3, "taxon": {"name": "Panthera tigris"},
            "photos": [{
                "id": 13, "license_code": "cc0",
                "url": "https://inaturalist-open-data.s3.amazonaws.com/photos/13/square.jpg",
            }],
        },
    ]
    rows = extract_observation_candidates(observations, species, set(), set())
    assert len(rows) == 1
    assert rows[0]["photo_id"] == 11
    assert rows[0]["license_code"] == "cc-by"
    assert rows[0]["observer_login"] == "observer"
    assert rows[0]["image_url"].endswith("/11/medium.jpg")


def test_image_validation():
    buffer = io.BytesIO()
    Image.new("RGB", (8, 8), color="green").save(buffer, format="JPEG")
    assert is_valid_image(buffer.getvalue())
    assert not is_valid_image(b"not an image")


def test_api_get_json_retries_connection_reset(monkeypatch):
    import io
    import scripts.acquire_inat_api as module

    calls = {"count": 0}

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return b'{"results": []}'

    def fake_urlopen(*args, **kwargs):
        calls["count"] += 1
        if calls["count"] == 1:
            raise ConnectionResetError("simulated reset")
        return Response()

    monkeypatch.setattr(module.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(module.time, "sleep", lambda _seconds: None)
    assert module.api_get_json("observations", {}) == {"results": []}
    assert calls["count"] == 2


def test_collect_manifest_checkpoints_after_species(tmp_path, monkeypatch):
    import scripts.acquire_inat_api as module

    species = [{
        "category_id": "12",
        "species_name": "Panthera leo",
        "common_name": "Lion",
        "class_dir": "Panthera_leo",
        "target_count": 1,
    }]
    observation = {
        "id": 100,
        "taxon": {"name": "Panthera leo"},
        "uri": "https://www.inaturalist.org/observations/100",
        "photos": [{
            "id": 200,
            "license_code": "cc0",
            "url": "https://inaturalist-open-data.s3.amazonaws.com/photos/200/square.jpg",
            "attribution": "Public domain",
        }],
    }
    monkeypatch.setattr(module, "resolve_taxon_id", lambda _name: 1)
    monkeypatch.setattr(module, "api_get_json", lambda *args, **kwargs: {"results": [observation]})
    monkeypatch.setattr(module.time, "sleep", lambda _seconds: None)
    checkpoint = tmp_path / "manifest.csv"
    rows = module.collect_manifest(species, checkpoint_path=checkpoint)
    assert len(rows) == 1
    assert checkpoint.exists()
    assert len(module.load_manifest(checkpoint)) == 1


def test_resolve_taxon_id_falls_back_to_inactive_taxa(monkeypatch):
    import scripts.acquire_inat_api as module

    calls = []

    def fake_api(endpoint, params):
        calls.append((endpoint, params))
        if endpoint == "taxa/autocomplete":
            return {"results": []}
        if params.get("is_active") == "false":
            return {"results": [{
                "id": 9876,
                "name": "Acanthis cabaret",
                "rank": "species",
                "is_active": False,
                "taxon_names": [],
            }]}
        return {"results": []}

    monkeypatch.setattr(module, "api_get_json", fake_api)
    assert module.resolve_taxon_id("Acanthis cabaret") == 9876
    assert any(endpoint == "taxa" for endpoint, _ in calls)





def test_download_image_bytes_retries_connection_reset_during_read(monkeypatch):
    import scripts.acquire_inat_api as module

    calls = {"count": 0}

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            calls["count"] += 1
            if calls["count"] == 1:
                raise ConnectionResetError("simulated reset while reading image")
            return b"image-bytes"

    def fake_urlopen(*args, **kwargs):
        return Response()

    monkeypatch.setattr(module.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(module.time, "sleep", lambda _seconds: None)
    assert module.download_image_bytes("https://example.org/image.jpg") == b"image-bytes"
    assert calls["count"] == 2


def test_download_manifest_images_reuses_only_valid_existing_files(tmp_path, monkeypatch):
    import scripts.acquire_inat_api as module
    from PIL import Image

    species_dir = tmp_path / "Panthera_leo"
    species_dir.mkdir()
    valid_path = species_dir / "10.jpg"
    Image.new("RGB", (8, 8), color="green").save(valid_path, format="JPEG")
    invalid_path = species_dir / "11.jpg"
    invalid_path.write_bytes(b"not an image")

    calls = []
    def fake_download(url, **kwargs):
        calls.append(url)
        buffer = io.BytesIO()
        Image.new("RGB", (8, 8), color="blue").save(buffer, format="JPEG")
        return buffer.getvalue()

    monkeypatch.setattr(module, "download_image_bytes", fake_download)
    monkeypatch.setattr(module.time, "sleep", lambda _seconds: None)
    rows = [
        {"species_name":"Panthera leo","photo_id":"10","image_url":"https://example.org/10.jpg"},
        {"species_name":"Panthera leo","photo_id":"11","image_url":"https://example.org/11.jpg"},
    ]
    saved = module.download_manifest_images(rows, tmp_path, pause=0)
    assert len(saved) == 2
    assert calls == ["https://example.org/11.jpg"]
    assert module.is_valid_image(valid_path.read_bytes())
    assert module.is_valid_image(invalid_path.read_bytes())
    assert invalid_path.read_bytes() != b"not an image"
