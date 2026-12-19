#!/usr/bin/env bash
# Non-destructive button guide into DFU mode for the iPhone SE 2020 on USB.
# It does not use ideviceenterrecovery (iOS 26.5 refused it). From iOS it
# prints the direct iOS-to-DFU button steps, counts down each step, watches
# USB for the DFU device (05ac:1227) in real time and stops as soon as DFU
# appears. It never restores, updates or erases the phone.
source "$(dirname -- "${BASH_SOURCE[0]}")/lib.sh"

need_cmd lsusb

WAIT=${SE2020_DFU_WAIT:-180}
DFU_PID=1227

# Direct iOS-to-DFU steps (iPhone 8 and later, no Home button).
PRESS_VOLUMES=${SE2020_DFU_PRESS_VOLUMES:-4}
HOLD_POWER=${SE2020_DFU_HOLD_POWER:-10}
HOLD_BOTH_IOS=${SE2020_DFU_HOLD_BOTH_IOS:-5}
KEEP_VOL_IOS=${SE2020_DFU_KEEP_VOL_IOS:-10}

# Recovery-to-DFU steps, if the phone is already in Recovery Mode.
GET_READY_REC=${SE2020_DFU_GET_READY:-3}
HOLD_BOTH_REC=${SE2020_DFU_HOLD_BOTH_REC:-4}
KEEP_VOL_REC=${SE2020_DFU_KEEP_VOL_REC:-12}

usb_apple_mode() {
    local dir vendor product
    for dir in /sys/bus/usb/devices/*; do
        [ -r "$dir/idVendor" ] || continue
        vendor=$(cat "$dir/idVendor" 2>/dev/null || true)
        [ "$vendor" = "05ac" ] || continue
        product=$(cat "$dir/idProduct" 2>/dev/null || true)
        case "$product" in
            12a8) printf 'normal\n'; return 0 ;;
            1281) printf 'recovery\n'; return 0 ;;
            1227) printf 'dfu\n'; return 0 ;;
            *) printf 'other:%s\n' "$product"; return 0 ;;
        esac
    done
    printf 'none\n'
}

has_dfu() {
    local dir vendor product
    for dir in /sys/bus/usb/devices/*; do
        [ -r "$dir/idVendor" ] || continue
        vendor=$(cat "$dir/idVendor" 2>/dev/null || true)
        [ "$vendor" = "05ac" ] || continue
        product=$(cat "$dir/idProduct" 2>/dev/null || true)
        [ "$product" = "$DFU_PID" ] && return 0
    done
    return 1
}

# Timed phase with a live countdown. USB is polled every 0.1 s while it runs.
# Returns 0 when DFU appears, 1 when the phase ends without DFU.
countdown() {
    local label=$1
    local seconds=$2
    local start end now elapsed rem sec
    local last=-1

    start=${EPOCHREALTIME/./}
    end=$((start + seconds * 1000000))
    while :; do
        if has_dfu; then
            printf '\r    DFU device detected!                  \n'
            return 0
        fi
        now=${EPOCHREALTIME/./}
        elapsed=$((now - start))
        if (( elapsed >= seconds * 1000000 )); then
            printf '\r    ...  0 s                              \n'
            return 1
        fi
        rem=$(( (seconds * 1000000 - elapsed) / 1000 ))
        sec=$(( (rem + 999) / 1000 ))
        if (( sec != last )); then
            printf '\r    %s: %2d s ' "$label" "$sec"
            last=$sec
        fi
        sleep 0.1
    done
}

show_dfu() {
    local serial
    serial=$(lsusb -v -d "05ac:${DFU_PID}" 2>/dev/null | awk '/iSerial/ {sub(/^[ \t]+iSerial[ \t]+[0-9]+[ \t]+/, ""); print; exit}')
    printf '\n'
    say "SUCCESS: the iPhone is in DFU mode (05ac:${DFU_PID})."
    echo "Release all buttons now."
    if [[ -n "$serial" ]]; then
        echo "USB serial: $serial"
    fi
    echo "Next: run scripts/pwn.sh for the PC-only pwned-DFU gate."
}

# One step of the guide. Returns 0 when DFU appears.
step() {
    local seconds=$1
    local message=$2
    local label=$3

    printf '\n>>> %s\n' "$message"
    if countdown "$label" "$seconds"; then
        return 0
    fi
    return 1
}

mode=$(usb_apple_mode)
if [[ "$mode" == "none" ]]; then
    say "Waiting up to ${WAIT} s for the iPhone on USB..."
    echo "Connect the iPhone to Wimblton with a data cable. Keep the cable connected."
    deadline=$((SECONDS + WAIT))
    while (( SECONDS < deadline )); do
        mode=$(usb_apple_mode)
        [[ "$mode" != "none" ]] && break
        sleep 0.5
    done
fi

case "$mode" in
    none)
        die "No Apple USB device found. Connect the iPhone to Wimblton and run this script again."
        ;;
    dfu)
        show_dfu
        exit 0
        ;;
    normal)
        say "iPhone found in iOS mode (05ac:12a8)."
        echo "Keep the cable connected. Do not unplug the phone."
        echo "This guide does not restore, update or erase the phone."
        echo
        echo "Steps:"
        echo "  1. Press Volume Up once, then Volume Down once."
        echo "  2. Hold Side (Power) until the screen goes black."
        echo "  3. Keep holding Side, also hold Volume Down for ${HOLD_BOTH_IOS} s."
        echo "  4. Release Side only. Keep holding Volume Down until DFU appears."

        step "$PRESS_VOLUMES" "NOW: PRESS Volume Up once, then PRESS Volume Down once. Do not hold them. Get ready to hold Side next." "Press Volume Up, then Volume Down" && { show_dfu; exit 0; }
        step "$HOLD_POWER" "NOW: PRESS AND HOLD Side (Power). Keep holding until the screen goes black." "Hold Side until black" && { show_dfu; exit 0; }
        step "$HOLD_BOTH_IOS" "KEEP HOLDING Side. NOW also PRESS AND HOLD Volume Down. Keep both held." "Hold Side + Volume Down" && { show_dfu; exit 0; }
        step "$KEEP_VOL_IOS" "NOW: RELEASE Side (Power) only. KEEP HOLDING Volume Down until DFU is detected." "Keep holding Volume Down" && { show_dfu; exit 0; }
        ;;
    recovery)
        say "iPhone found in Recovery Mode (05ac:1281)."
        echo "Keep the cable connected. Do not unplug the phone."
        echo "This guide does not restore, update or erase the phone."

        step "$GET_READY_REC" "GET READY: do not press any button yet." "Get ready" && { show_dfu; exit 0; }
        step "$HOLD_BOTH_REC" "NOW: PRESS AND HOLD Side (Power) and Volume Down together." "Hold both buttons" && { show_dfu; exit 0; }
        step "$KEEP_VOL_REC" "NOW: RELEASE Side (Power) only. KEEP HOLDING Volume Down until DFU is detected." "Keep holding Volume Down" && { show_dfu; exit 0; }
        ;;
    *)
        die "Unexpected Apple USB device mode: $mode. The phone was not changed."
        ;;
esac

printf '\n'
warn "DFU mode (05ac:1227) did not appear."
echo "Release all buttons. The phone will restart into iOS by itself."
echo "Nothing was written to the phone. Run scripts/guide-dfu.sh to try again."
exit 1
