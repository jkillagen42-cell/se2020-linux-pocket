# Recovery and rollback

Erasing iOS is a one-way operation for the phone's iOS 26.5 installation. Apple
now signs newer iOS builds. The iPhone SE 2020's current signed IPSW should be
downloaded and verified before a restore.

## Rollback from the disk-file test

A disk-file install does not erase internal storage. To return to iOS:

1. Power off the disk-file Linux.
2. Put the phone in DFU mode.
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
the controller/port logs.

## Recovery files

- `scripts/recover-ios.sh` — restore the latest signed IPSW to an iPhone SE 2020.
- `scripts/recover-linux.sh` — reinstall the Linux root filesystem.
- `scripts/collect-logs.sh` — collect D79 logs from USB or Wi-Fi.
- `docs/TESTING.md` — gate record and status rules.
