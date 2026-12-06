from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from beetshelf.app import create_app
from beetshelf.library import Beets
from beetshelf.settings import Settings


@pytest.fixture
def music(tmp_path: Path) -> Path:
    path = tmp_path / "music"
    path.mkdir()
    return path


@pytest.fixture
def beets_config(tmp_path: Path, music: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    # Keeps the developer's own beets config out of the tests.
    monkeypatch.setenv("BEETSDIR", str(tmp_path / "beetsdir"))
    path = tmp_path / "config.yaml"
    path.write_text(f"directory: {music}\nlibrary: {tmp_path / 'library.db'}\nplugins: []\n")
    return path


@pytest.fixture
def static(tmp_path: Path) -> Path:
    """No built web UI unless a test writes one."""
    return tmp_path / "static"


@pytest.fixture
def client(beets_config: Path, static: Path) -> Iterator[TestClient]:
    app = create_app(Settings(beets_config=beets_config), static=static)
    with TestClient(app) as client:
        yield client


@pytest.fixture
def beets(client: TestClient) -> Beets:
    return client.app.state.beets  # ty: ignore[missing-attribute]
