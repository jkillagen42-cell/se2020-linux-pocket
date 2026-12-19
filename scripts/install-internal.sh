#!/usr/bin/env bash
# DESTRUCTIVE: erase iOS and install Minimal Alpine on the internal storage.
# This refuses to run until the pwned-DFU, RAM and disk-file desktop gates pass.
source "$(dirname -- "${BASH_SOURCE[0]}")/lib.sh"

need_cmd orchard
need_cmd sudo

if ! launcher require-install; then
    echo "The internal install is gated. Run: se2020-linux status" >&2
    exit 2
fi

say "WARNING: this erases iOS 26.5 and partitions on the internal NVMe."
echo "The latest signed iOS can be restored later; it is not a return to 26.5."
echo "The disk-file test should already have shown XFCE + Onboard working."
printf 'Type ERASE to continue: '
read -r answer
[[ "$answer" == "ERASE" ]] || die "Not confirmed; nothing was erased."

say "Booting the Orchard RAM remove-ios session"
orchard run hardware-check

if ! orchard_running; then
    die "The RAM session did not answer. No internal partition was deleted."
fi

say "Verifying the storage fence before deleting iOS partitions"
if ! orchard exec -- sh -c 'test -e /run/storage-fence && cat /run/storage-fence.warn 2>/dev/null; for d in /sys/class/block/nvme*; do [ -e "$d" ] && echo "${d##*/} $(blockdev --getro /dev/${d##*/})"; done'; then
    die "The storage fence could not be checked. Stop before deleting anything."
fi

if ! confirm "Delete the iOS partitions on nvme0n1 (GPT kept)? This is irreversible"; then
    die "Stopped before deleting iOS partitions."
fi

say "Deleting the iOS partitions in the RAM session"
orchard exec -- sh -c '
set -eu
# Follow Orchard docs/remove-ios.md: pause the automatic read-only fence,
# make the disk writable, remove every partition, keep the GPT.
rm -f /run/storage-fence-paused
touch /run/storage-fence-pause
i=0
while [ ! -e /run/storage-fence-paused ] && [ "$i" -lt 10 ]; do sleep 1; i=$((i + 1)); done
blockdev --setrw /dev/nvme0n1
sfdisk --delete /dev/nvme0n1
sfdisk -l /dev/nvme0n1
rm -f /run/storage-fence-pause
'

say "Restarting into DFU for the install"
if ! orchard dfu enter; then
    die "Could not enter DFU automatically. Put the phone in DFU by hand, then run scripts/pwn.sh and orchard install alpine --no-split."
fi

say "Pawning again for the internal install"
"$ROOT/scripts/pwn.sh"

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

say "Installing Minimal Alpine to the internal storage (--no-split)"
orchard install alpine --no-split --yes --ssh \
    --password-file "$secrets/password" --pin-file "$secrets/pin"

say "Booting the internal Linux installation"
orchard launch

say "Internal install finished. The phone is running Orchard Minimal Alpine."
echo "Provision XFCE + Onboard over USB with:"
echo "  scripts/provision-desktop.sh"
echo "After touch, Wi-Fi, XFCE and Onboard work, record:"
echo "  se2020-linux record internal-install pass \"what you saw\""
