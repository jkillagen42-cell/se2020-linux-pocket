#!/usr/bin/env bash
# One-click, read-only qualification for Wimblton. Runs diagnostics, simulated
# device self-tests, a compile check (no module load), host doctor and status,
# then writes a redacted report with recovery instructions under logs/.
# It never loads a module, never resets USB and never writes to the phone.
source "$(dirname -- "${BASH_SOURCE[0]}")/lib.sh"

need_cmd python3

say "One-click Wimblton qualification (read-only; no phone writes, no module load)"
python3 "$ROOT/launcher/qualify.py" "$@"
status=$?

if [[ -d "$ROOT/logs" ]]; then
    say "Latest qualification reports:"
    ls -1t "$ROOT/logs"/qualify-* 2>/dev/null | head -4 || true
fi
say "No module was loaded, no USB controller was reset and no phone storage was touched."
exit "$status"
