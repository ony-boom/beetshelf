# beetshelf

A web UI for a [beets](https://beets.io) music library: browse it, import into
it, and fix what an unattended import got wrong, without a terminal.

> **Status:** skeleton. The app runs and reports on your library; the
> features below are planned.

- Browse the library, and edit tags.
- An inbox of new downloads: pick a MusicBrainz match, paste a release, or
  import as is.
- See what an unattended (`quiet`) import skipped, and why.
- Find albums split in two by name variants, and merge them.

It runs beets in-process, as one Python app on one port. No Redis or other
services.

## Install

beetshelf uses your existing beets config and library. It listens on
`127.0.0.1:8338` by default, and has no login yet: put it behind a reverse
proxy with auth if it's reachable by others.

### Docker

```sh
docker run -d -p 8338:8338 \
  -e PUID=1000 -e PGID=1000 \
  -v /path/to/beets-config:/config \
  -v /path/to/music:/music \
  ghcr.io/ony-boom/beetshelf
```

`/config` is `BEETSDIR`, laid out like [linuxserver/beets](https://docs.linuxserver.io/images/docker-beets/),
so its config folder works as is.

### NixOS

```nix
{
  inputs.beetshelf.url = "github:ony-boom/beetshelf";

  # In your configuration:
  imports = [ inputs.beetshelf.nixosModules.default ];
  services.beetshelf = {
    enable = true;
    settings = {
      directory = "/srv/music";
      plugins = [ "musicbrainz" ];
    };
    readWritePaths = [ "/srv/music" "/srv/downloads" ];
  };
}
```

See [`nix/module.nix`](nix/module.nix) for every option.

### pip / uv

```sh
uv tool install beetshelf
beetshelf serve
```

## Configuration

Environment variables:

| Variable | Default | |
| --- | --- | --- |
| `BEETSHELF_HOST` | `127.0.0.1` | |
| `BEETSHELF_PORT` | `8338` | |
| `BEETSHELF_BEETS_CONFIG` | unset | A beets config applied over the default one, like `beet -c` |
| `BEETSHELF_LOG_LEVEL` | `info` | |
| `BEETSHELF_LOG_JSON` | `false` | |
| `BEETSDIR` | `~/.config/beets` | beets' own: where it looks for `config.yaml` |

## Development

Needs Nix (`nix develop`, or direnv), or uv, Python 3.13+, Node 24 and pnpm.

```sh
just setup   # dependencies and git hooks
just dev     # API on :8338, UI with hot reload on :5173
just check   # lint, types, tests
just gen     # regenerate the web client after API changes
```

See [docs/architecture.md](docs/architecture.md) for how it fits together.

## License

MIT
