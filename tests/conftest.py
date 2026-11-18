import shutil
from pathlib import Path

import pytest

from cdm import manifest

FIX = Path(__file__).parent / "fixtures"


@pytest.fixture
def fixture_env(tmp_path, monkeypatch):
    data = tmp_path / "data"
    shutil.copytree(FIX, data)
    monkeypatch.setattr(manifest, "DATA", data)
    monkeypatch.setattr(manifest, "RESULTS", tmp_path / "results")
    monkeypatch.setattr(manifest, "MANIFEST", tmp_path / "MANIFEST.json")
    return tmp_path
