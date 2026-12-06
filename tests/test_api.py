from pathlib import Path

from beets.library import Item
from fastapi.testclient import TestClient
from inline_snapshot import snapshot

from beetshelf.library import Beets


def test_status_counts_library(client: TestClient, beets: Beets, music: Path) -> None:
    beets.lib.add(Item(title="Sea", path=bytes(music / "sea.flac")))

    library = client.get("/api/status").json()["library"]

    assert library == snapshot({"albums": 0, "items": 1, "directory": str(music)})


def test_unknown_api_route_is_404(client: TestClient) -> None:
    assert client.get("/api/nope").status_code == 404
