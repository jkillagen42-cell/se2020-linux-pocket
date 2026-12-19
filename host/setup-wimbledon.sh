#!/usr/bin/env bash
set -euo pipefail

ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
say() { printf '\033[1m==>\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33mwarning:\033[0m %s\n' "$*" >&2; }

if ! grep -q '^ID=ubuntu' /etc/os-release 2>/dev/null; then
    warn "This host setup targets Zorin OS 18.2 / Ubuntu 24.04. Continuing anyway."
fi
if grep -q '^VERSION_ID="24.04"' /etc/os-release 2>/dev/null; then
    :
else
    warn "Expected Ubuntu 24.04 base (Zorin OS 18.2). The host script may need adjustment."
fi

say "Host: $(. /etc/os-release 2>/dev/null; printf '%s %s' "${NAME:-Linux}" "${VERSION:-}")"
say "Kernel: $(uname -r)"
say "Architecture: $(uname -m)"
if [[ "$(uname -m)" != "x86_64" ]]; then
    warn "The bundled Orchard host inputs are pinned for x86_64. Other architectures need matching assets."
fi

say "Installing host packages (no phone is touched)"
sudo apt-get update
sudo apt-get install -y --no-install-recommends \
    ca-certificates curl git python3 python3-venv python3-pip \
    jq build-essential pkg-config autoconf automake libtool \
    dkms pciutils usbutils libusb-1.0-0-dev \
    libimobiledevice-utils idevicerestore libirecovery-1.0-3 \
    podman qemu-user-static binfmt-support \
    libxml2-dev libssl-dev libzip-dev zlib1g-dev \
    shellcheck udev

say "Installing kernel headers for $(uname -r)"
if ! sudo apt-get install -y "linux-headers-$(uname -r)"; then
    warn "linux-headers-$(uname -r) not found; trying linux-headers-generic"
    sudo apt-get install -y linux-headers-generic
fi

if [[ -d /usr/lib/binfmt.d ]] || command -v update-binfmts >/dev/null 2>&1; then
    if command -v update-binfmts >/dev/null 2>&1; then
        sudo update-binfmts --enable qemu-aarch64 2>/dev/null || true
    fi
fi

say "Installing pinned Orchard tools from deps.lock"
install_sha=$(awk -F'"' '/install_script_sha256/ {print $2; exit}' "$ROOT/deps.lock")
install_url=$(awk -F'"' '/install_script_url/ {print $2; exit}' "$ROOT/deps.lock")
[[ -n "$install_url" && -n "$install_sha" ]] || { echo "deps.lock is missing the Orchard tools pin" >&2; exit 1; }
tmp=$(mktemp)
trap 'rm -f "$tmp"' EXIT
curl -fsSL "$install_url" -o "$tmp"
echo "$install_sha  $tmp" | sha256sum -c -
sh "$tmp" --cli

if [[ ":$PATH:" != *":$HOME/.local/bin:"* ]]; then
    export PATH="$HOME/.local/bin:$PATH"
fi
say "Orchard tools version: $(orchard --version 2>/dev/null || true)"

say "Installing the simple launcher entry"
chmod +x "$ROOT"/scripts/*.sh "$ROOT"/host/*.sh \
    "$ROOT"/launcher/se2020-linux "$ROOT"/launcher/se2020.py
bash "$ROOT/host/install-launcher.sh"

say "Host setup complete. Run host/doctor.sh next. No phone storage was touched."
