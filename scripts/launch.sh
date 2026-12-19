#!/usr/bin/env bash
# Start the installed Orchard Linux system. If it is already running, do nothing.
source "$(dirname -- "${BASH_SOURCE[0]}")/lib.sh"

need_cmd orchard

if orchard_running; then
    say "An Orchard Linux system is already running."
else
    say "Launching the installed Linux system from pwned DFU"
    orchard launch
fi

echo "Provision the desktop over USB with: scripts/provision-desktop.sh"
echo "If the desktop is not running, on the phone console:"
echo "  export DISPLAY=:0"
echo "  se2020-desktop-start"
echo "For a cold boot, reconnect the phone and run scripts/pwn.sh first."
