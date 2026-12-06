# List recipes
default:
    @just --list

# Install dependencies and git hooks
setup:
    uv sync
    pnpm --dir web install
    prek install

# API on :8338 (reloading), and the UI with hot reload on :5173
dev:
    #!/usr/bin/env bash
    trap 'kill 0' EXIT
    uv run beetshelf serve --reload &
    pnpm --dir web dev

# Regenerate the web client after API changes
gen:
    uv run beetshelf openapi > web/openapi.json
    pnpm --dir web gen

fmt:
    uv run ruff format
    uv run ruff check --fix
    pnpm --dir web format
    nix fmt .

check:
    uv run ruff format --check
    uv run ruff check
    uv run ty check
    uv run pytest
    pnpm --dir web format:check
    pnpm --dir web lint
    pnpm --dir web typecheck

# Wheel and sdist, with the web UI inside, in dist/
build:
    pnpm --dir web build
    uv build

# Update nix/web.nix after web/pnpm-lock.yaml changes
web-hash:
    #!/usr/bin/env bash
    set -euo pipefail
    sed -i 's|hash = "sha256-[^"]*";|hash = "";|' nix/web.nix
    # The build is meant to fail, printing the hash it got.
    hash=$( (nix build .#web 2>&1 || true) | sed -n 's/.*got: *//p')
    sed -i "s|hash = \"\";|hash = \"$hash\";|" nix/web.nix
    echo "$hash"
