#!/usr/bin/env bash
# Collect logs for a phone test. This writes only to logs/ on Wimbledon.
source "$(dirname -- "${BASH_SOURCE[0]}")/lib.sh"

mkdir -p "$ROOT/logs"
stamp=$(date +%Y%m%d-%H%M%S)
dir="$ROOT/logs/$stamp"
mkdir -p "$dir"

say "Writing host logs to $dir"
{
    echo "== date =="; date -u
    echo "== uname =="; uname -a
    echo "== os =="; cat /etc/os-release 2>/dev/null || true
    echo "== lspci usb =="; lspci -nnk 2>/dev/null | grep -A3 -i usb || true
    echo "== lsusb tree =="; lsusb -t 2>/dev/null || true
    echo "== DFU =="; lsusb -v -d 05ac:1227 2>/dev/null || sudo -n lsusb -v -d 05ac:1227 2>/dev/null || true
    echo "== orchard devices =="; orchard devices 2>&1 || true
} > "$dir/host.txt" 2>&1

if orchard_running; then
    say "Collecting the running Linux report"
    orchard exec -- sh -c '
        echo "== uname =="; uname -a
        echo "== hardware-check =="; cat /run/hardware-check.txt 2>/dev/null || true
        echo "== storage fence =="; cat /run/storage-fence.warn 2>/dev/null || true
        echo "== dmesg =="; dmesg 2>/dev/null || cat /run/dmesg.txt 2>/dev/null || true
        echo "== input =="; ls -l /dev/input 2>/dev/null || true
        echo "== network =="; ip addr 2>/dev/null || true
    ' > "$dir/phone.txt" 2>&1 || warn "Could not collect the running Linux report"
else
    echo "No running Orchard system; phone-side logs unavailable." > "$dir/phone.txt"
fi

say "Logs saved under $dir"
echo "Review/redact serial numbers and ECIDs before publishing."
