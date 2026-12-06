"""The one place beetshelf touches beets.

beets keeps its config and plugins in globals, so a process holds one `Beets`.
Since beets 2.10, item paths resolve against a context variable set only in
the thread that opened the library: code reading paths from another thread
must run inside `lib.music_dir_context()`.
"""

import os
from dataclasses import dataclass
from pathlib import Path

from beets import config, plugins
from beets.library import Library


@dataclass(frozen=True, slots=True, kw_only=True)
class LibraryStats:
    albums: int
    items: int
    directory: Path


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
