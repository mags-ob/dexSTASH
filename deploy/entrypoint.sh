#!/bin/sh
# Runs as root just long enough to make sure the data folder belongs to the
# app user (PUID/PGID, default 1000), then starts the app as that user.
set -e
PUID="${PUID:-1000}"
PGID="${PGID:-1000}"
mkdir -p /srv/data
if [ "$(id -u)" = "0" ]; then
    # Only what belongs to someone else (a new folder, PUID/PGID changed, a file made as root) changes owner:
    # changing every one of thousands of card pictures on each start made it slow. Looking costs little.
    find /srv/data \( ! -user "$PUID" -o ! -group "$PGID" \) -exec chown "$PUID:$PGID" {} +
    exec setpriv --reuid="$PUID" --regid="$PGID" --clear-groups "$@"
fi
exec "$@"
