#!/usr/bin/env bash
# Provision Minimal Alpine with XFCE and Onboard from Wimbledon. The phone must
# already be booted into Linux (RAM or disk-file) and on Wi-Fi for apk downloads.
source "$(dirname -- "${BASH_SOURCE[0]}")/lib.sh"

need_cmd orchard
need_cmd tar

if ! orchard_running; then
    die "No running Orchard Linux system. Boot the RAM or disk-file system first."
fi

if ! orchard exec -- sh -c 'ip route 2>/dev/null | grep -q default || ping -c1 -W2 1.1.1.1 >/dev/null 2>&1'; then
    warn "The running Linux system has no default route."
    echo "Connect its Wi-Fi first, for example:"
    echo "  orchard exec -- iwctl station wlan0 scan"
    echo "  orchard exec -- iwctl station wlan0 connect \"YOUR SSID\""
    echo "Then rerun this script."
    exit 1
fi

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
tar -C "$ROOT/rootfs" -cf "$work/rootfs.tar" .
say "Pushing the XFCE/Onboard rootfs configuration over USB"
orchard push "$work/rootfs.tar" /tmp/se2020-rootfs.tar

orchard exec -- sh -c 'rm -rf /tmp/se2020-rootfs && mkdir -p /tmp/se2020-rootfs && tar -xf /tmp/se2020-rootfs.tar -C /tmp/se2020-rootfs'

say "Installing XFCE, Onboard and Xorg packages on the phone"
orchard exec -- sh -c 'SE2020_ROOTFS=/tmp/se2020-rootfs doas sh /tmp/se2020-rootfs/usr/local/sbin/se2020-desktop-setup install'

say "Copying XFCE, Onboard and screen configuration"
orchard exec -- sh -c 'SE2020_ROOTFS=/tmp/se2020-rootfs doas sh /tmp/se2020-rootfs/usr/local/sbin/se2020-desktop-setup config'

say "Desktop provisioned."
echo "On a console on the phone, sign in as tablet and run:"
echo "  se2020-desktop-start"
echo "Then test touch, the Onboard keyboard, file manager and Wi-Fi."
echo "After it works, record disk-desktop (or internal-install if already installed):"
echo "  se2020-linux record disk-desktop pass \"what you saw\""
