#!/bin/sh
# Like linuxserver images: with PUID/PGID, run as that user and own /config.
set -eu
if [ "$(id -u)" = 0 ] && [ -n "${PUID:-}" ]; then
  PGID="${PGID:-$PUID}"
  chown "$PUID:$PGID" /config
  exec setpriv --reuid="$PUID" --regid="$PGID" --clear-groups "$@"
fi
exec "$@"
