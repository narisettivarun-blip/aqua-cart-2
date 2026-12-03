"""Boots the real Streamlit script headlessly (needs `pip install streamlit`)."""
import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402


def test_logged_out_screen_renders(tmp_path, monkeypatch):
    monkeypatch.setenv("AQUACART_DB", str(tmp_path / "smoke.db"))
    at = AppTest.from_file("streamlit_app.py", default_timeout=30).run()
    assert not at.exception
    assert any("Aqua Cart" in m.value for m in at.markdown)
