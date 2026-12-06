from pathlib import Path

import pytest
from beets.library import Album, Item
from fastapi.testclient import TestClient
from inline_snapshot import snapshot

from beetshelf.library import Beets


def add_album(beets: Beets, music: Path, name: str, artist: str, tracks: int = 2) -> Album:
    folder = music / artist / name
    folder.mkdir(parents=True)
    items = [
        Item(
            title=f"{name} {n}",
            # A featured artist sorts the first track last, by beets' default order.
            artist=artist if n > 1 else f"{artist} feat. Halsey",
            albumartist=artist,
            album=name,
            track=n,
            disc=1,
            year=2017,
            path=bytes(folder / f"{n:02}.flac"),
        )
        for n in range(1, tracks + 1)
    ]
    return beets.lib.add_album(items)


@pytest.fixture
def her(beets: Beets, music: Path) -> Album:
    album = add_album(beets, music, "Her", "BTS", tracks=3)
    add_album(beets, music, "Wings", "BTS")
    add_album(beets, music, "Blue", "Joni Mitchell")
    return album


@pytest.mark.usefixtures("her")
def test_list_albums_pages_in_beets_order(client: TestClient) -> None:
    page = client.get("/api/albums", params={"limit": 2, "offset": 1}).json()

    assert [a["album"] for a in page["albums"]] == ["Wings", "Blue"]
    assert page["total"] == 3


@pytest.mark.usefixtures("her")
def test_list_albums_takes_a_beets_query(client: TestClient) -> None:
    page = client.get("/api/albums", params={"q": "albumartist:BTS her"}).json()

    assert page == snapshot(
        {
            "albums": [
                {
                    "id": 1,
                    "album": "Her",
                    "albumartist": "BTS",
                    "year": 2017,
                    "albumtypes": [],
                    "tracks": 3,
                    "art_version": None,
                }
            ],
            "total": 1,
        }
    )


def test_list_albums_rejects_a_bad_query(client: TestClient) -> None:
    assert client.get("/api/albums", params={"q": "year:abc"}).status_code == 400


def test_get_album_lists_tracks(client: TestClient, her: Album, music: Path) -> None:
    album = client.get(f"/api/albums/{her.id}").json()

    assert album["path"] == str(music / "BTS" / "Her")
    assert [(t["track"], t["title"]) for t in album["items"]] == [
        (1, "Her 1"),
        (2, "Her 2"),
        (3, "Her 3"),
    ]


def test_get_album_missing_is_404(client: TestClient) -> None:
    assert client.get("/api/albums/99").status_code == 404


def test_get_album_art(client: TestClient, beets: Beets, her: Album, music: Path) -> None:
    assert client.get(f"/api/albums/{her.id}/art").status_code == 404

    cover = music / "BTS" / "Her" / "cover.jpg"
    cover.write_bytes(b"jpeg")
    with beets.lib.music_dir_context():
        her.artpath = bytes(cover)
        her.store()

    def art_version() -> str | None:
        return client.get("/api/albums", params={"q": "her"}).json()["albums"][0]["art_version"]

    version = art_version()
    assert version
    art = client.get(f"/api/albums/{her.id}/art")
    assert art.content == b"jpeg"
    assert "immutable" in art.headers["cache-control"]

    cover.write_bytes(b"a new jpeg")
    assert art_version() not in {None, version}
