#!/usr/bin/env bash
set -euo pipefail

ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
BIN="$HOME/.local/bin"
APPS="$HOME/.local/share/applications"
mkdir -p "$BIN" "$APPS"

ln -sfn "$ROOT/launcher/se2020-linux" "$BIN/se2020-linux"
chmod +x "$ROOT/launcher/se2020-linux" "$ROOT/launcher/se2020.py" \
    "$ROOT/launcher/panel.py" "$ROOT/launcher/diag.py" "$ROOT/launcher/qualify.py"

# The main desktop entry opens the unified graphical panel.
cat > "$APPS/se2020-linux.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=iPhone SE 2020 Project Panel
Comment=Device information, DFU help, host checks and research for the iPhone SE 2020
Exec=$ROOT/launcher/se2020-linux panel
Icon=computer
Terminal=false
Categories=Development;Utility;
EOF

# The terminal entry keeps the original action menu.
cat > "$APPS/se2020-linux-terminal.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=iPhone SE 2020 Linux (terminal menu)
Comment=Build and test the iPhone SE 2020 Linux pocket computer
Exec=$ROOT/launcher/se2020-linux
Icon=terminal
Terminal=true
Categories=Development;Utility;
EOF

# One-click read-only qualification report.
cat > "$APPS/se2020-qualify.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=iPhone SE 2020 Qualification (read-only)
Comment=One-click read-only host and phone qualification with recovery instructions
Exec=$ROOT/launcher/se2020-linux qualify
Icon=utilities-system-monitor
Terminal=true
Categories=Development;Utility;
EOF

echo "Installed $BIN/se2020-linux and the desktop entries (panel, terminal menu, qualification)."
