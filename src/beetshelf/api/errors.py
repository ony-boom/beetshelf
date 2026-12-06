from pydantic import BaseModel


class HTTPError(BaseModel):
    """The body FastAPI sends with an `HTTPException`."""

    detail: str


def responses(*codes: int) -> dict[int | str, dict]:
    return {code: {"model": HTTPError} for code in codes}
