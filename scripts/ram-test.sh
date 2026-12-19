#!/usr/bin/env bash
# Boot Orchard's RAM-only hardware-check payload. Nothing is installed or erased.
source "$(dirname -- "${BASH_SOURCE[0]}")/lib.sh"

need_cmd orchard
require_gate pwned-dfu

say "Booting the RAM hardware-check payload from pwned DFU"
say "Internal storage stays read-only; this does not install Linux or erase iOS."
orchard run hardware-check

say "Running the checks in the RAM system"
if ! orchard exec -- hardware-check; then
    warn "Automatic hardware-check invocation did not complete."
    echo "Open a shell with 'orchard shell' and run: hardware-check touch; hardware-check storage; hardware-check wifi" >&2
    echo "orchard shell"
    exit 1
fi

say "The payload wrote /run/hardware-check.txt and /run/dmesg.txt"
printf '\n'
orchard exec -- sh -c 'cat /run/hardware-check.txt 2>/dev/null || true; echo; echo "--- dmesg ---"; cat /run/dmesg.txt 2>/dev/null || dmesg 2>/dev/null | tail -n 80 || true' || true
printf '\n'
echo "Record the actual observations (these gates still need the physical phone):"
echo "  se2020-linux record ram-touch pass|fail \"what you saw\""
echo "  se2020-linux record ram-wifi pass|fail \"what you saw\""
echo "  se2020-linux record ram-storage pass|fail \"what you saw\""
echo "Do not continue to the disk-file or internal install while any of these is failed."
