"""The one place beetshelf touches beets.

beets keeps its config and plugins in globals, so a process holds one `Beets`.
Since beets 2.10, item paths resolve against a context variable set only in
the thread that opened the library, so methods reading paths bind it first.
"""

import hashlib
import logging
import os
from dataclasses import asdict, dataclass
from itertools import islice
from pathlib import Path
from stat import S_ISREG

from beets import config, plugins
from beets.dbcore import InvalidQueryError
from beets.library import Album, Item, Library
from mediafile import FileTypeError, ImageType, MediaFile, UnreadableFileError

log = logging.getLogger(__name__)


class QueryError(ValueError):
    """A query beets can't parse."""


class CoverUnreadableError(Exception):
    """A track that may embed a cover can't be read now."""


@dataclass(frozen=True, slots=True)
class EmbeddedArt:
    data: bytes
    mime_type: str


@dataclass(frozen=True, slots=True, kw_only=True)
class LibraryStats:
    albums: int
    items: int
    directory: Path


@dataclass(frozen=True, slots=True, kw_only=True)
class AlbumSummary:
    id: int
    album: str
    albumartist: str
    year: int | None
    albumtypes: list[str]
    tracks: int
    # Changes with the cover, so its URL can be cached for good. From the
    # cover file, or else the first track, which may or may not embed one.
    # None with neither.
    art_version: str | None


@dataclass(frozen=True, slots=True, kw_only=True)
class AlbumPage:
    albums: list[AlbumSummary]
    total: int


@dataclass(frozen=True, slots=True, kw_only=True)
class Track:
    id: int
    disc: int
    track: int
    title: str
    artist: str
    length: float
    format: str
    bitrate: int
    path: Path


@dataclass(frozen=True, slots=True, kw_only=True)
class AlbumDetail(AlbumSummary):
    label: str
    country: str
    genres: list[str]
    mb_albumid: str
    path: Path | None
    items: list[Track]


class Beets:
    def __init__(self, config_file: Path | None = None) -> None:
        # Like `beet -c`: the user's config, then the given file over it.
        config.clear()
        config.read()
        if config_file is not None:
            config.set_file(str(config_file))
        plugins.load_plugins()
        self.lib = Library(config["library"].as_path(), config["directory"].as_filename())
        plugins.send("library_opened", lib=self.lib)

    def close(self) -> None:
        # Connections are per thread, so request threads leave theirs open.
        self.lib._close()

    def stats(self) -> LibraryStats:
        with self.lib.transaction() as tx:
            (albums,) = tx.query("SELECT COUNT(*) FROM albums")[0]
            (items,) = tx.query("SELECT COUNT(*) FROM items")[0]
        return LibraryStats(
            albums=albums, items=items, directory=Path(os.fsdecode(self.lib.directory))
        )

    def albums(self, query: str = "", *, offset: int = 0, limit: int = 60) -> AlbumPage:
        """Albums matching a `beet ls -a` query, in the configured order."""
        with self.lib.music_dir_context():
            try:
                results = self.lib.albums(query)
            except InvalidQueryError as e:
                raise QueryError(str(e)) from e
            albums = list(islice(results, offset, offset + limit))
            tracks = self._tracks([_id(album) for album in albums])
            return AlbumPage(
                albums=[_summary(album, *tracks.get(_id(album), (0, None))) for album in albums],
                total=len(results),
            )

    def album(self, album_id: int) -> AlbumDetail | None:
        with self.lib.music_dir_context():
            album = self.lib.get_album(album_id)
            if album is None:
                return None
            # By position, as _tracks orders them: the default item sort starts
            # with the artist.
            items = sorted(album.items(), key=lambda item: (item.disc, item.track, item.id))
            return AlbumDetail(
                **asdict(_summary(album, len(items), items[0].filepath if items else None)),
                label=album.label,
                country=album.country,
                genres=list(album.genres),
                mb_albumid=album.mb_albumid,
                path=Path(os.fsdecode(album.item_dir())) if items else None,
                items=[_track(item) for item in items],
            )

    def art(self, album_id: int) -> Path | EmbeddedArt | None:
        """The album's cover file, or else the cover its first track embeds.

        Raises `CoverUnreadableError` if that track can't be read.
        """
        with self.lib.music_dir_context():
            album = self.lib.get_album(album_id)
            if album is None:
                return None
            if (path := album.art_filepath) and path.is_file():
                return path
            first = self._tracks([album_id]).get(album_id)
        # A missing file is no cover, as for its version.
        return _embedded_art(first[1]) if first and first[1].is_file() else None

    def _tracks(self, album_ids: list[int]) -> dict[int, tuple[int, Path]]:
        """Each album's number of tracks, and its first one."""
        if not album_ids:
            return {}
        marks = ",".join("?" * len(album_ids))
        with self.lib.transaction() as tx:
            rows = tx.query(
                f"SELECT album_id, path FROM items WHERE album_id IN ({marks}) "  # noqa: S608
                "ORDER BY disc, track, id",
                album_ids,
            )
        to_path = Item._type("path").from_sql
        tracks: dict[int, tuple[int, Path]] = {}
        for album_id, path in rows:
            count, first = tracks.get(album_id, (0, None))
            tracks[album_id] = (count + 1, first or Path(os.fsdecode(to_path(path))))
        return tracks


def _summary(album: Album, tracks: int, first: Path | None) -> AlbumSummary:
    return AlbumSummary(
        id=_id(album),
        album=album.album,
        albumartist=album.albumartist,
        year=album.year or None,
        albumtypes=list(album.albumtypes),
        tracks=tracks,
        art_version=_file_version(album.art_filepath) or _file_version(first),
    )


def _embedded_art(path: Path) -> EmbeddedArt | None:
    try:
        tags = MediaFile(path)
    except FileTypeError:
        return None
    except (OSError, UnreadableFileError) as e:
        raise CoverUnreadableError(path) from e
    try:
        images = tags.images or []
    except Exception:
        # Decoding a malformed picture can raise most anything; it stays
        # malformed until the file changes.
        log.warning("Ignoring the unreadable pictures in %s", path, exc_info=True)
        return None
    front = [image for image in images if image.type == ImageType.front]
    image = (front or images or [None])[0]
    if image is None or not image.data:
        return None
    return EmbeddedArt(image.data, image.mime_type or "application/octet-stream")


def _file_version(path: Path | None) -> str | None:
    # The change time, not mtime: taggers can keep a file's mtime, but any write
    # or replacement changes its ctime or inode. The path too: album ids are
    # reused.
    if path is None:
        return None
    try:
        stat = path.stat()
    except OSError:
        return None
    if not S_ISREG(stat.st_mode):
        # Not what art() would serve.
        return None
    key = os.fsencode(path) + f"\0{stat.st_ctime_ns}\0{stat.st_ino}\0{stat.st_size}".encode()
    return hashlib.blake2b(key, digest_size=8).hexdigest()


def _track(item: Item) -> Track:
    return Track(
        id=_id(item),
        disc=item.disc,
        track=item.track,
        title=item.title,
        artist=item.artist,
        length=item.length,
        format=item.format,
        bitrate=item.bitrate,
        path=item.filepath,
    )


def _id(model: Album | Item) -> int:
    # Set on everything read from the library.
    if model.id is None:
        raise ValueError(f"{model!r} is not in the library")
    return model.id
