#!/usr/bin/env bash
# Open the graphical, non-destructive DFU guide for the iPhone SE 2020.
# The guide has a manual Start button, a 10-second preparation countdown,
# spoken instructions, beeps, a button diagram and live USB detection.
# It does not use ideviceenterrecovery (iOS 26.5 refused it) and never
# restores, updates or erases the phone.
source "$(dirname -- "${BASH_SOURCE[0]}")/lib.sh"

need_cmd python3

say "Starting the graphical DFU guide (local web page)."
say "Press START on the page when you can hold the phone. The phone must stay on USB."
exec python3 "$ROOT/scripts/dfu-guide.py" "$@"
