#!/usr/bin/env bash
# Trigger the PC-only xHCI/usbliter8 T8030 path and leave the iPhone pwned.
# This writes no flash. A reboot returns the phone to iOS if it was in iOS.
source "$(dirname -- "${BASH_SOURCE[0]}")/lib.sh"

need_cmd lsusb
need_cmd make
need_cmd sudo

serial_text() {
    if command -v lsusb >/dev/null 2>&1; then
        lsusb -v -d 05ac:1227 2>/dev/null || sudo lsusb -v -d 05ac:1227 2>/dev/null || true
    fi
}

serial_is_pwnd() {
    local text
    text=$(serial_text)
    grep -aq 'CPID:8030' <<< "$text" &&
        grep -aq 'PWND:\[usbliter8\]' <<< "$text"
}

wait_for_pwnd() {
    local i
    for i in 1 2 3 4 5; do
        serial_is_pwnd && return 0
        sleep 1
    done
    return 1
}

if ! lsusb -d 05ac:1227 >/dev/null 2>&1; then
    die "No Apple DFU device (05ac:1227). Put the iPhone in DFU mode, unlocked and trusted where iOS is running."
fi

if serial_is_pwnd; then
    say "Already pwned: CPID:8030 ... PWND:[usbliter8]"
    launcher record pwned-dfu pass "lsusb observed CPID:8030 and PWND:[usbliter8]" || true
    exit 0
fi

say "Building the PC-only xHCI trigger"
make -C "$ROOT/pc-trigger"

if [[ ! -f "$ROOT/pc-trigger/se2020_xhci.ko" ]]; then
    die "The trigger module did not build. Check /lib/modules/$(uname -r)/build (host/setup-wimbledon.sh)."
fi

PORT=${SE2020_XHCI_PORT:-0}
TIMEOUT_MS=${SE2020_XHCI_TIMEOUT_MS:-15000}
MODE=${SE2020_XHCI_MODE:-0}
BDF=${SE2020_XHCI_BDF:-}

say "Loading the trigger (controller=${BDF:-auto from the DFU device}, port=${PORT:-auto}, timeout=${TIMEOUT_MS} ms, mode=${MODE}). It will take over that xHCI controller briefly."
sudo modprobe -r se2020_xhci 2>/dev/null || true
if ! sudo insmod "$ROOT/pc-trigger/se2020_xhci.ko" port="$PORT" timeout_ms="$TIMEOUT_MS" mode="$MODE" bdf="$BDF"; then
    die "The trigger module did not load. See dmesg; the xHCI driver was restored by the module."
fi

result=$(cat /sys/module/se2020_xhci/parameters/result 2>/dev/null || printf 'unknown')
detail=$(cat /sys/module/se2020_xhci/parameters/detail 2>/dev/null || printf '')
sudo rmmod se2020_xhci 2>/dev/null || true

case "$result" in
    1)
        if wait_for_pwnd; then
            say "Pwned DFU observed${detail:+: $detail}"
            launcher record pwned-dfu pass "PC-only xHCI trigger${detail:+: $detail}; lsusb observed PWND:[usbliter8]"
            say "The phone remains in pwned DFU. Run: scripts/ram-test.sh"
        else
            warn "The module sent the sequence but lsusb did not show PWND:[usbliter8]${detail:+ ($detail)}"
            echo "Do not record pwned-dfu yet. Check the USB port and lsusb -v output." >&2
            echo "No storage was written; a reboot returns the phone to iOS." >&2
            exit 1
        fi
        ;;
    2)
        say "The phone was already pwned${detail:+: $detail}"
        if wait_for_pwnd; then
            launcher record pwned-dfu pass "PC-only trigger found an existing pwned DFU${detail:+: $detail}"
        else
            warn "The module reported pwned but lsusb did not show PWND:[usbliter8]"
        fi
        ;;
    3)
        say "Diagnostic only: ${detail:-addressed the device}"
        echo "No short-setup sequence was sent and no pwned-DFU gate was recorded."
        ;;
    *)
        warn "The trigger did not observe PWND:[usbliter8] (result=${result}${detail:+; $detail})"
        echo "No storage was written. Check the USB port, enter DFU again and retry." >&2
        echo "Do not erase iOS until the pwned-DFU gate is recorded." >&2
        exit 1
        ;;
esac
