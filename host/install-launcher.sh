#!/usr/bin/env bash
set -euo pipefail

ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
BIN="$HOME/.local/bin"
APPS="$HOME/.local/share/applications"
mkdir -p "$BIN" "$APPS"

ln -sfn "$ROOT/launcher/se2020-linux" "$BIN/se2020-linux"
chmod +x "$ROOT/launcher/se2020-linux" "$ROOT/launcher/se2020.py"

cat > "$APPS/se2020-linux.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=iPhone SE 2020 Linux
Comment=Build and test the iPhone SE 2020 Linux pocket computer
Exec=$ROOT/launcher/se2020-linux
Icon=computer
Terminal=true
Categories=Development;Utility;
EOF

echo "Installed $BIN/se2020-linux and the desktop launcher entry."
