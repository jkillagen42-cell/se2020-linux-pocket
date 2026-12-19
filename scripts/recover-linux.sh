#!/usr/bin/env bash
# Reinstall Minimal Alpine on the internal storage after a failed Linux boot.
# The phone must be in pwned DFU and the internal storage already belongs to Linux.
source "$(dirname -- "${BASH_SOURCE[0]}")/lib.sh"

need_cmd orchard
require_gate pwned-dfu

say "Reinstalling Minimal Alpine to the existing Linux storage"
echo "This does not restore iOS. Use scripts/recover-ios.sh to return to iOS."
secrets=$(mktemp -d)
trap 'rm -rf "$secrets"' EXIT
if [[ -n "${SE2020_PASSWORD:-}" && -n "${SE2020_PIN:-}" ]]; then
    umask 077
    printf '%s' "$SE2020_PASSWORD" > "$secrets/password"
    printf '%s' "$SE2020_PIN" > "$secrets/pin"
else
    ask_secret_file "Linux user password: " "$secrets/password"
    ask_secret_file "6-digit lock PIN: " "$secrets/pin"
fi

orchard install alpine --no-split --yes --ssh \
    --password-file "$secrets/password" --pin-file "$secrets/pin"
orchard launch
echo "After it boots, run: scripts/provision-desktop.sh"
