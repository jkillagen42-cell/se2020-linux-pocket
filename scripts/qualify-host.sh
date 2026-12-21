#!/usr/bin/env bash
# Read-only host and phone qualification for Wimblton.
# Runs the diagnostics, build check (compiles only), host doctor and saves a
# redacted report under logs/. It never loads a module, never resets USB and
# never writes to the phone.
source "$(dirname -- "${BASH_SOURCE[0]}")/lib.sh"

need_cmd python3

say "Read-only device and host diagnostics"
python3 "$ROOT/launcher/diag.py" --build-check --save-log || warn "Diagnostics reported a problem; see the output above."

if [[ -x "$ROOT/host/doctor.sh" ]] || [[ -f "$ROOT/host/doctor.sh" ]]; then
    say "Host doctor (informational)"
    bash "$ROOT/host/doctor.sh" || warn "One or more host tools are missing. Run host/setup-wimbledon.sh."
fi

say "Current phone gate status"
python3 "$ROOT/launcher/se2020.py" status || true

say "No module was loaded, no USB controller was reset and no phone storage was touched."
echo "Saved redacted diagnostics are under: $ROOT/logs"
