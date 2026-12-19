#!/usr/bin/env bash
# Install Minimal Alpine to a PC disk file and boot it. Internal phone storage
# remains untouched, so this is the repeatable desktop test before erasing iOS.
source "$(dirname -- "${BASH_SOURCE[0]}")/lib.sh"

need_cmd orchard
require_gate pwned-dfu
require_gate ram-touch
require_gate ram-wifi
require_gate ram-storage

DISK_DIR=${SE2020_DISK_DIR:-$HOME/.local/share/orchard/disks}
mkdir -p "$DISK_DIR"

say "Installing Orchard Minimal Alpine to a disk file on Wimbledon"
echo "No internal phone storage is erased in this step."
if [[ -n "${SE2020_PASSWORD:-}" && -n "${SE2020_PIN:-}" ]]; then
    umask 077
    printf '%s' "$SE2020_PASSWORD" > "$DISK_DIR/.se2020-password"
    printf '%s' "$SE2020_PIN" > "$DISK_DIR/.se2020-pin"
    CLEAN_SECRETS=1
else
    ask_secret_file "Linux user password: " "$DISK_DIR/.se2020-password"
    ask_secret_file "6-digit lock PIN: " "$DISK_DIR/.se2020-pin"
    CLEAN_SECRETS=1
fi
trap 'if [[ "${CLEAN_SECRETS:-0}" == 1 ]]; then rm -f "$DISK_DIR/.se2020-password" "$DISK_DIR/.se2020-pin"; fi' EXIT

orchard install alpine --disk --yes --no-ssh \
    --password-file "$DISK_DIR/.se2020-password" \
    --pin-file "$DISK_DIR/.se2020-pin"

say "Booting the disk-file Linux from pwned DFU"
orchard launch --disk

say "The disk-file system is running. Internal phone storage is untouched."
echo "Next, from another terminal:"
echo "  scripts/provision-desktop.sh"
echo "or connect over USB and provision XFCE + Onboard from the launcher."
echo "After you verify touch, Wi-Fi, XFCE and Onboard:"
echo "  se2020-linux record disk-desktop pass \"what you saw\""
echo "Only then is the internal install gate open."
