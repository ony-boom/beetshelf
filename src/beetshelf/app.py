from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from beetshelf import __version__, api, log
from beetshelf.library import Beets
from beetshelf.settings import Settings

# Filled by `pnpm build` in web/; absent in development, where Vite serves the UI.
STATIC = Path(__file__).parent / "static"


def create_app(settings: Settings, *, static: Path = STATIC) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
        app.state.beets = beets = Beets(settings.beets_config)
        yield
        beets.close()

    app = FastAPI(
        title="beetshelf",
        version=__version__,
        lifespan=lifespan,
        # Operation ids become the generated client's function names.
        generate_unique_id_function=lambda route: route.name,
    )
    app.include_router(api.router)
    if (static / "index.html").is_file():
        _serve_web(app, static.resolve())
    return app


def from_env() -> FastAPI:
    """For uvicorn, which imports it by name so it can reload."""
    settings = Settings()
    log.configure(settings.log_level, json=settings.log_json)
    return create_app(settings)


def _serve_web(app: FastAPI, static: Path) -> None:
    app.mount("/assets", StaticFiles(directory=static / "assets"), name="assets")

    # Client-side routes all load index.html.
    @app.get("/{path:path}", include_in_schema=False)
    def web(path: str) -> FileResponse:
        if path == "api" or path.startswith("api/"):
            raise HTTPException(status_code=404)
        file = (static / path).resolve()
        if path and file.is_relative_to(static) and file.is_file():
            return FileResponse(file)
        return FileResponse(static / "index.html")
