#!/usr/bin/env bash
# Backwards-compatible wrapper: the old qualification script now forwards to
# the one-click read-only qualification utility (scripts/qualify-wimbledon.sh).
source "$(dirname -- "${BASH_SOURCE[0]}")/lib.sh"
exec bash "$ROOT/scripts/qualify-wimbledon.sh" "$@"
