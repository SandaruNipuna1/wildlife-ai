from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_streamlit_home_page_renders_without_errors():
    app_path = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(str(app_path), default_timeout=20).run()
    assert not app.exception
    assert any("Explore the wild." in item.value for item in app.markdown)
