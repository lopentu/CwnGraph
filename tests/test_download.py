import sys
import types

import pytest

from CwnGraph import download


@pytest.fixture
def fake_gdown(monkeypatch, tmp_path):
    """Replace gdown with a module whose download() returns ``result``."""
    module = types.ModuleType("gdown")
    module.result = None

    def fake_download(id, quiet):
        if module.result is not None:
            (tmp_path / "work" / module.result).write_bytes(b"image")
        return module.result

    module.download = fake_download
    monkeypatch.setitem(sys.modules, "gdown", module)
    (tmp_path / "work").mkdir()
    (tmp_path / "cache").mkdir()
    monkeypatch.chdir(tmp_path / "work")
    monkeypatch.setattr(download, "get_cache_dir", lambda: tmp_path / "cache")
    return module


def test_download_image_raises_if_gdown_returns_none(fake_gdown):
    # cache_dir / None used to raise an unrelated TypeError
    with pytest.raises(RuntimeError, match="could not download .*abc123"):
        download.download_image("abc123")


def test_download_image_moves_the_file_to_the_cache(fake_gdown, tmp_path):
    fake_gdown.result = "image.pyobj"
    download.download_image("abc123")
    assert (tmp_path / "cache" / "image.pyobj").read_bytes() == b"image"
    assert not (tmp_path / "work" / "image.pyobj").exists()
