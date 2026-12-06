import shutil
from pathlib import Path

import pytest
from beets.library import Album, Item
from fastapi.testclient import TestClient
from inline_snapshot import snapshot
from mediafile import Image, ImageType, MediaFile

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


def art_version(client: TestClient, album: Album) -> str | None:
    return client.get(f"/api/albums/{album.id}").json()["art_version"]


def test_get_album_art_from_cover_file(
    client: TestClient, beets: Beets, her: Album, music: Path
) -> None:
    assert art_version(client, her) is None
    assert client.get(f"/api/albums/{her.id}/art").status_code == 404

    cover = music / "BTS" / "Her" / "cover.jpg"
    cover.write_bytes(b"jpeg")
    with beets.lib.music_dir_context():
        her.artpath = bytes(cover)
        her.store()

    version = art_version(client, her)
    assert version
    art = client.get(f"/api/albums/{her.id}/art", params={"v": version})
    assert art.content == b"jpeg"
    assert "immutable" in art.headers["cache-control"]

    cover.write_bytes(b"a new jpeg")
    assert art_version(client, her) not in {None, version}


# A few frames of silence: enough of an MP3 to carry tags.
SILENCE = (b"\xff\xfb\x90\x00" + bytes(413)) * 10
PNG = b"\x89PNG\r\n\x1a\n" + bytes(16)


def add_mp3_album(beets: Beets, music: Path, cover: bytes | None) -> Album:
    path = music / "Joni Mitchell" / "Blue" / "01.mp3"
    path.parent.mkdir(parents=True)
    path.write_bytes(SILENCE)
    if cover:
        tags = MediaFile(path)
        tags.images = [Image(b"other", type=ImageType.back), Image(cover, type=ImageType.front)]
        tags.save()
    return beets.lib.add_album([Item(album="Blue", track=1, path=bytes(path))])


def test_get_album_art_embedded_in_first_track(
    client: TestClient, beets: Beets, music: Path
) -> None:
    album = add_mp3_album(beets, music, cover=PNG)

    art = client.get(f"/api/albums/{album.id}/art", params={"v": art_version(client, album)})

    assert art.headers["content-type"] == "image/png"
    assert art.content == PNG


def test_get_album_art_none_embedded(client: TestClient, beets: Beets, music: Path) -> None:
    album = add_mp3_album(beets, music, cover=None)
    # Not known until the track is read, when the cover is asked for.
    version = art_version(client, album)
    assert version

    versioned = client.get(f"/api/albums/{album.id}/art", params={"v": version})
    unversioned = client.get(f"/api/albums/{album.id}/art")

    assert versioned.status_code == unversioned.status_code == 404
    assert "immutable" in versioned.headers["cache-control"]
    assert "cache-control" not in unversioned.headers


def test_album_list_and_page_agree_on_the_first_track(
    client: TestClient, beets: Beets, music: Path
) -> None:
    folder = music / "Various" / "Mix"
    folder.mkdir(parents=True)
    items = []
    # Untagged positions: the artist alone would order these Z, then A.
    for artist in ["Z", "A"]:
        path = folder / f"{artist}.mp3"
        path.write_bytes(SILENCE)
        items.append(Item(album="Mix", artist=artist, track=0, path=bytes(path)))
    album = beets.lib.add_album(items)

    listed = client.get("/api/albums", params={"q": "Mix"}).json()["albums"][0]

    assert listed["art_version"] == art_version(client, album)


def test_get_album_art_unreadable_is_not_cached(
    client: TestClient, beets: Beets, music: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    album = add_mp3_album(beets, music, cover=PNG)
    version = art_version(client, album)

    def unreadable(path: Path) -> None:
        raise OSError(5, "Input/output error", str(path))

    monkeypatch.setattr("beetshelf.library.MediaFile", unreadable)
    art = client.get(f"/api/albums/{album.id}/art", params={"v": version})

    assert art.status_code == 503
    assert "cache-control" not in art.headers


def test_get_album_art_malformed_picture(
    client: TestClient, beets: Beets, music: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    album = add_mp3_album(beets, music, cover=PNG)

    class Malformed:
        def __init__(self, path: Path) -> None:
            pass

        @property
        def images(self) -> list[Image]:
            raise ValueError("Incorrect padding")

    monkeypatch.setattr("beetshelf.library.MediaFile", Malformed)

    assert client.get(f"/api/albums/{album.id}/art").status_code == 404


def test_art_version_changes_with_a_retag_that_keeps_mtime(
    client: TestClient, beets: Beets, music: Path
) -> None:
    album = add_mp3_album(beets, music, cover=PNG)
    track = music / "Joni Mitchell" / "Blue" / "01.mp3"
    version = art_version(client, album)

    # As a tagger keeping timestamps would: same size, same mtime, new file.
    retagged = track.with_suffix(".tmp")
    retagged.write_bytes(track.read_bytes().replace(PNG, PNG[:-1] + b"\x01"))
    shutil.copystat(track, retagged)
    retagged.replace(track)

    assert art_version(client, album) != version


def test_art_version_ignores_a_cover_path_that_is_not_a_file(
    client: TestClient, beets: Beets, music: Path
) -> None:
    album = add_mp3_album(beets, music, cover=PNG)
    version = art_version(client, album)

    with beets.lib.music_dir_context():
        album.artpath = bytes(music / "Joni Mitchell" / "Blue")
        album.store()

    assert art_version(client, album) == version
    assert client.get(f"/api/albums/{album.id}/art").content == PNG
