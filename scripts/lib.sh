#!/usr/bin/env bash
# Shared shell helpers. All scripts are run from the repository checkout.
set -euo pipefail

ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
export SE2020_ROOT="$ROOT"
export PATH="$HOME/.local/bin:$PATH"

say() { printf '\033[1m==>\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33mwarning:\033[0m %s\n' "$*" >&2; }
die() { printf '\033[1;31merror:\033[0m %s\n' "$*" >&2; exit 1; }

launcher() {
    python3 "$ROOT/launcher/se2020.py" "$@"
}

require_gate() {
    local gate=$1
    if ! launcher require-gate "$gate" >/dev/null 2>&1; then
        die "Phone gate '$gate' is not recorded as passed. Run: se2020-linux status"
    fi
}

need_cmd() {
    command -v "$1" >/dev/null 2>&1 || die "Missing command '$1'. Run host/setup-wimbledon.sh."
}

confirm() {
    local prompt=$1
    printf '%s [y/N] ' "$prompt"
    local reply
    read -r reply
    case "$reply" in
        y|Y|yes|YES) return 0 ;;
        *) return 1 ;;
    esac
}

ask_secret_file() {
    local prompt=$1
    local out=$2
    printf '%s' "$prompt"
    IFS= read -r -s value
    printf '\n'
    [[ -n "$value" ]] || die "Empty value"
    umask 077
    printf '%s' "$value" > "$out"
}

# A running Orchard system is reached over USB or SSH. This helper says whether
# an installed/RAM system answers, but does not itself start one.
orchard_running() {
    command -v orchard >/dev/null 2>&1 && orchard exec -- true >/dev/null 2>&1
}
