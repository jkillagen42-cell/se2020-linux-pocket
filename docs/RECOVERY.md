# Recovery and rollback

Erasing iOS is a one-way operation for the phone's iOS 26.5 installation. Apple
now signs newer iOS builds. The iPhone SE 2020's current signed IPSW should be
downloaded and verified before a restore. On 2026-12-21 the signed builds for
`iPhone12,8` were **iOS 27.3.1 (24C101)** and **iOS 27.3.1 (24C101)**. iOS 27.2.1
(24B156) and all 26.x builds are unsigned.

## One-click qualification and recovery report

Run this first; it is read-only and never loads a module, resets USB or writes
to the phone:

```sh
bash scripts/qualify-wimbledon.sh     # or: se2020-linux qualify / make qualify
```

It runs the diagnostics, 20 simulated-device self-tests, a compile check, the
host doctor and gate status, then writes a redacted report under `logs/`
(`qualify-*.txt` and `qualify-*.json`) with all recovery steps below. The panel
has the same button and a Recovery section.

## Before any experimental step

1. Run `python3 launcher/diag.py` and save a redacted report.
2. Back up the phone with libimobiledevice (`idevicebackup2 backup`); check that
   the backup finishes. The project does not automate backups; use the tool
   directly and keep the backup directory private.
3. Confirm `scripts/recover-ios.sh` can find and checksum the latest signed
   IPSW. The script verifies SHA-256 before it touches the phone.
4. Do not run anything destructive while a gate is failed or not recorded.

## Rollback from the disk-file test

A disk-file install does not erase internal storage. To return to iOS:

1. Power off the disk-file Linux.
2. Put the phone in DFU mode (use `scripts/guide-dfu.sh` if needed).
3. Restore the latest signed iPhone12,8 IPSW with `scripts/recover-ios.sh`.

This leaves the internal partitions as they were. It is the safest repeatable
test.

## Recovery after the internal install

1. Put the phone in DFU mode (or pwned DFU if the trigger is needed).
2. Run `scripts/recover-ios.sh`.
3. Follow the Apple signing result; a matching local BuildManifest is not
   authorization to restore an unsigned build.

The script downloads only the latest signed IPSW and verifies its SHA-256. It
uses `idevicerestore` when available. This is open-source recovery on Linux;
Apple's own tools are Finder on macOS and Apple Devices on Windows.

## After a failed PC-only trigger

- A failed trigger writes no storage. Reboot the phone to return to iOS.
- If the phone stays in DFU, unplug and retry the DFU guide; DFU alone does not
  erase anything.
- If the xHCI controller does not rebind, run `sudo modprobe xhci_pci` or reboot
  the PC.
- Do not erase iOS to "fix" a failed trigger.

## Path B rollback (if a tethered downgrade is ever attempted)

A tethered downgrade to iOS 13.4–16.6.1 is not a return to iOS 26.5. To leave a
downgraded iOS and return to current iOS, restore the latest signed IPSW in DFU
with `scripts/recover-ios.sh` (or Finder/Apple Devices). Saved SHSH blobs cannot
restore 26.5 on A12+ because SEP and baseband must be signed at restore time.

## If Linux boots but the desktop does not

- Try `Ctrl-Alt-F2` for a text console, or keep the serial console.
- Re-run `scripts/collect-logs.sh` from the launcher.
- Check `dmesg` for `apple_z2`, `brcmfmac`, `nvme` and `simpledrm`.
- Boot the RAM session again; do not erase internal storage to test a desktop
  configuration.

## If the PC-only trigger stops pawning

The trigger is experimental. Reboot the phone and retry with the cable directly
on a USB 2.0-capable port. If the controller needs re-binding, the trigger
script restores `xhci_hcd` before returning. A failed attempt does not write to
flash. If repeated attempts fail, stop before the destructive stage and collect
the controller/port logs (`python3 launcher/diag.py --save-log`).

## Recovery files

- `scripts/qualify-wimbledon.sh` / `launcher/qualify.py` — one-click read-only qualification report with recovery instructions.
- `scripts/recover-ios.sh` — restore the latest signed IPSW to an iPhone SE 2020.
- `scripts/recover-linux.sh` — reinstall the Linux root filesystem.
- `scripts/collect-logs.sh` — collect D79 logs from USB or Wi-Fi.
- `launcher/diag.py` — read-only mode, controller and log report.
- `docs/TESTING.md` — gate record and status rules.
