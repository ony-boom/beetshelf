from typing import Annotated

from fastapi import Depends, Request

from beetshelf.library import Beets


def _beets(request: Request) -> Beets:
    return request.app.state.beets


BeetsDep = Annotated[Beets, Depends(_beets)]
