#!/usr/bin/env bash
# Restore the latest signed iPhone SE 2020 IPSW. This erases the Linux install;
# it is not a return to iOS 26.5 (Apple now signs newer builds).
source "$(dirname -- "${BASH_SOURCE[0]}")/lib.sh"

need_cmd curl
need_cmd python3
need_cmd sha256sum
need_cmd idevicerestore

mkdir -p "$ROOT/state/ipsw"
json="$ROOT/state/ipsw/iPhone12,8.json"
say "Looking up the latest signed iPhone12,8 IPSW"
curl -fsSL 'https://api.ipsw.me/v4/device/iPhone12,8?type=ipsw' -o "$json"

readarray -t ipsw_info < <(python3 - "$json" <<'PY'
import json, sys
with open(sys.argv[1], encoding='utf-8') as f:
    data = json.load(f)
for fw in data.get('firmwares', []):
    if fw.get('signed'):
        print(fw['version'])
        print(fw['buildid'])
        print(fw['url'])
        print(fw.get('sha256sum', ''))
        break
PY
)
[[ ${#ipsw_info[@]} -eq 4 ]] || die "No signed iPhone12,8 IPSW found in the ipsw.me response."

version=${ipsw_info[0]}
build=${ipsw_info[1]}
url=${ipsw_info[2]}
sha=${ipsw_info[3]}
file="$ROOT/state/ipsw/iPhone12,8_${version}_${build}_Restore.ipsw"

say "Latest signed: iOS ${version} (${build})"
if [[ -f "$file" && -n "$sha" ]]; then
    echo "Checking the existing download"
    printf '%s  %s\n' "$sha" "$file" | sha256sum -c - || rm -f "$file"
fi
if [[ ! -f "$file" ]]; then
    say "Downloading $url"
    curl -fL --retry 3 --continue-at - "$url" -o "$file"
fi
if [[ -n "$sha" ]]; then
    printf '%s  %s\n' "$sha" "$file" | sha256sum -c -
fi

if ! lsusb -d 05ac:1227 >/dev/null 2>&1; then
    echo "Connect the iPhone in DFU mode, then rerun this script." >&2
    exit 1
fi

if ! confirm "Restore iOS $version and erase the Linux install?"; then
    die "Stopped; nothing was restored."
fi

say "Running idevicerestore -e"
echo "If it says the phone is not in the expected DFU state, run scripts/pwn.sh first."
if idevicerestore -e "$file"; then
    say "Restore finished."
    echo "Record the actual result when the phone reaches iOS:"
    echo "  se2020-linux record recovery-ios pass \"iOS $version restored\""
else
    warn "idevicerestore did not complete. Do not erase again until you read logs and docs/RECOVERY.md."
    exit 1
fi
