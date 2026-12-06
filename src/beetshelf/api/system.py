from importlib.metadata import version

from fastapi import APIRouter
from pydantic import BaseModel

from beetshelf import __version__
from beetshelf.api.deps import BeetsDep

router = APIRouter(tags=["system"])


class LibraryStatus(BaseModel):
    albums: int
    items: int
    directory: str


class Status(BaseModel):
    version: str
    beets_version: str
    library: LibraryStatus


@router.get("/status")
def get_status(beets: BeetsDep) -> Status:
    stats = beets.stats()
    return Status(
        version=__version__,
        beets_version=version("beets"),
        library=LibraryStatus(
            albums=stats.albums, items=stats.items, directory=str(stats.directory)
        ),
    )
