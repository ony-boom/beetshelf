# syntax=docker/dockerfile:1
# Bundling JS is platform-independent, so do it once, natively.
FROM --platform=$BUILDPLATFORM node:24-slim AS web
RUN npm install --global pnpm@12.9.0
WORKDIR /web
COPY web/package.json web/pnpm-lock.yaml ./
RUN pnpm install --frozen-lockfile
COPY web/ ./
RUN pnpm exec vite build --outDir /static

FROM python:3.14-slim-trixie AS build
COPY --from=ghcr.io/astral-sh/uv:0.13.13 /uv /bin/
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never UV_NO_DEV=1
WORKDIR /app
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --locked --no-install-project
COPY pyproject.toml uv.lock README.md LICENSE ./
COPY src ./src
COPY --from=web /static ./src/beetshelf/static
RUN --mount=type=cache,target=/root/.cache/uv uv sync --locked --no-editable

FROM python:3.14-slim-trixie
COPY --from=build /app/.venv /app/.venv
COPY docker/entrypoint.sh /usr/local/bin/entrypoint
# Same layout as linuxserver/beets, so its /config works as is.
ENV PATH=/app/.venv/bin:$PATH BEETSDIR=/config BEETSHELF_HOST=0.0.0.0
VOLUME /config
EXPOSE 8338
ENTRYPOINT ["entrypoint"]
CMD ["beetshelf", "serve"]
