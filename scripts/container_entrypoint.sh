#!/bin/sh
set -eu

if [ "$(id -u)" -eq 0 ]; then
    mkdir -p /app/data/state /app/data/logs /app/outputs
    chown -R appuser:appgroup /app/data /app/outputs
    exec gosu appuser:appgroup "$@"
fi

exec "$@"
