#!/bin/sh
set -eu

if [ -d /app/static-seed ]; then
    mkdir -p /app/static
    cp -an /app/static-seed/. /app/static/ 2>/dev/null || true
fi

exec "$@"
