from typing import Annotated

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse

from beetshelf.api.deps import BeetsDep
from beetshelf.api.errors import responses
from beetshelf.library import AlbumDetail, AlbumPage, QueryError

router = APIRouter(prefix="/albums", tags=["albums"])


@router.get("", responses=responses(400))
def list_albums(
    beets: BeetsDep,
    q: Annotated[str, Query(description="A beets query, as for `beet ls -a`")] = "",
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=500)] = 60,
) -> AlbumPage:
    try:
        return beets.albums(q, offset=offset, limit=limit)
    except QueryError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@router.get("/{album_id}", responses=responses(404))
def get_album(beets: BeetsDep, album_id: int) -> AlbumDetail:
    if (album := beets.album(album_id)) is None:
        raise HTTPException(status_code=404)
    return album


@router.get("/{album_id}/art", response_class=FileResponse, responses=responses(404))
def get_album_art(beets: BeetsDep, album_id: int) -> FileResponse:
    if (path := beets.art(album_id)) is None:
        raise HTTPException(status_code=404)
    # The UI adds the cover's version to the URL, so a URL never changes content.
    return FileResponse(path, headers={"Cache-Control": "public, max-age=31536000, immutable"})
