#!/usr/bin/env bash
set -euo pipefail

ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
export PATH="$HOME/.local/bin:$PATH"
fail=0
check() {
    local name=$1; shift
    if "$@" >/dev/null 2>&1; then
        printf 'ok   %s\n' "$name"
    else
        printf 'MISS %s\n' "$name"
        fail=1
    fi
}

echo "Wimbledon host doctor (no phone needed)"
echo "Kernel: $(uname -r), arch: $(uname -m)"
check "Zorin 18 / Ubuntu 24.04 base" bash -c '. /etc/os-release; [[ ( "${ID:-}" == zorin && "${VERSION_ID:-}" == 18 ) || ( "${ID:-}" == ubuntu && "${VERSION_ID:-}" == 24.04 ) ]]'
check "git" command -v git
check "curl" command -v curl
check "python3" command -v python3
check "jq" command -v jq
check "shellcheck" command -v shellcheck
check "make" command -v make
check "dkms" command -v dkms
check "kernel headers" test -e "/lib/modules/$(uname -r)/build"
check "lspci" command -v lspci
check "lsusb" command -v lsusb
check "libusb headers" test -e /usr/include/libusb-1.0/libusb.h
check "idevicerestore" command -v idevicerestore
check "idevicebackup2" command -v idevicebackup2
check "podman" command -v podman
check "qemu-aarch64-static" command -v qemu-aarch64-static
check "orchard" command -v orchard

if command -v orchard >/dev/null 2>&1; then
    echo
    echo "Orchard host check:"
    orchard doctor || fail=1
    echo
    echo "Orchard devices (no storage write):"
    orchard devices || true
fi

echo
echo "USB controllers:"
lsusb -t 2>/dev/null || true
lspci -nnk 2>/dev/null | grep -A3 -i usb || true

echo
if [[ $fail -eq 0 ]]; then
    echo "Host checks passed. Phone-side gates still require the physical phone."
else
    echo "One or more host tools are missing. Run host/setup-wimbledon.sh." >&2
fi
exit "$fail"
