import argparse
import json
import sys

import uvicorn

from beetshelf import __version__, log
from beetshelf.app import create_app
from beetshelf.settings import Settings


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="beetshelf", description="A web UI for beets.")
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)
    serve = commands.add_parser("serve", help="run the web server")
    serve.add_argument("--host", help="overrides BEETSHELF_HOST")
    serve.add_argument("--port", type=int, help="overrides BEETSHELF_PORT")
    serve.add_argument("--reload", action="store_true", help="restart on code changes")
    commands.add_parser("openapi", help="print the API schema as JSON, for the web client")
    args = parser.parse_args(argv)

    settings = Settings()
    if args.command == "openapi":
        sys.stdout.write(json.dumps(create_app(settings).openapi(), indent=2) + "\n")
        return

    log.configure(settings.log_level, json=settings.log_json)
    uvicorn.run(
        "beetshelf.app:from_env",
        factory=True,
        host=args.host or settings.host,
        port=args.port or settings.port,
        reload=args.reload,
        log_config=None,
    )
