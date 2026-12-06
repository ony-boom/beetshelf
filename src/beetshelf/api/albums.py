from pathlib import Path
from typing import Annotated

import structlog
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse, JSONResponse, Response

from beetshelf.api.deps import BeetsDep
from beetshelf.api.errors import responses
from beetshelf.library import (
    AlbumDetail,
    AlbumPage,
    CoverUnreadableError,
    EmbeddedArt,
    QueryError,
)

router = APIRouter(prefix="/albums", tags=["albums"])
log = structlog.get_logger()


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


@router.get(
    "/{album_id}/art",
    response_class=Response,
    responses={200: {"content": {"image/*": {}}}, **responses(404, 503)},
)
def get_album_art(
    beets: BeetsDep,
    album_id: int,
    v: Annotated[str | None, Query(description="The album's `art_version`")] = None,
) -> Response:
    try:
        cover = beets.art(album_id)
    except CoverUnreadableError as e:
        log.warning("cover unreadable", album_id=album_id, path=str(e), exc_info=e.__cause__)
        # Not cached: it may be readable next time.
        return JSONResponse({"detail": "Couldn't read the cover"}, status_code=503)
    # A versioned URL's answer never changes, a 404 included: a new cover is a
    # new version.
    headers = {"Cache-Control": "public, max-age=31536000, immutable"} if v else {}
    match cover:
        case Path() as path:
            return FileResponse(path, headers=headers)
        case EmbeddedArt(data, mime_type):
            return Response(data, media_type=mime_type, headers=headers)
        case None:
            return JSONResponse({"detail": "No cover"}, status_code=404, headers=headers)
