# Status

**No physical-phone result is recorded yet.** Do not mark a phone-side item complete until the result is entered here with the date and the `STATUS.md` note from the launcher.

Legend:

- **HOST DEV COMPLETE** — implemented and checked on Wimbledon/Zorin only, with no phone involved.
- **PHONE TEST REQUIRED** — cannot be completed without the physical iPhone SE 2020.
- **DESTRUCTIVE — PHONE TEST REQUIRED** — erases iOS or storage and must not run until the preceding gates pass.

## Host development on Wimbledon

| Area | State | Notes |
| --- | --- | --- |
| Repository scaffold, docs and packaging | HOST DEV COMPLETE | Source archive and checksums are produced on the host. |
| Zorin 18.2 dependency setup | HOST DEV COMPLETE | `host/setup-wimbledon.sh`; no phone writes. |
| PC-only xHCI trigger source and unit tests | HOST DEV COMPLETE | Compile/unit tests only. The module now selects the xHCI controller that owns the Apple DFU device (`05ac:1227`) instead of the first xHCI controller, supports 32/64-byte contexts, writes 64-bit xHCI registers high-dword first, and approximates the T8030 `reset_dma_buf` raw OUT step with a lone Data Stage TRB. The hardware trigger remains a phone test. |
| Launcher menu and gating logic | HOST DEV COMPLETE | The install action refuses to run without recorded gate results. |
| XFCE + Onboard rootfs configuration | HOST DEV COMPLETE | Files are staged for installation; not yet tested on the phone. |
| Recovery scripts and instructions | HOST DEV COMPLETE | Instructions only; restore/recovery is a phone test. |

## Physical iPhone SE 2020 tests

| Gate | State | What must be observed |
| --- | --- | --- |
| PC-only pwn trigger | PHONE TEST REQUIRED | `lsusb` or DFU serial shows `CPID:8030 ... PWND:[usbliter8]`. |
| Orchard RAM boot | PHONE TEST REQUIRED | `orchard run hardware-check` completes from pwned DFU. |
| Touch | PHONE TEST REQUIRED | `/dev/input/event*` reports the panel and touch clicks land correctly. |
| Wi-Fi | PHONE TEST REQUIRED | `wlan0` scans, associates and gets DHCP. |
| Storage read | PHONE TEST REQUIRED | `hardware-check storage` completes its NVMe read. |
| Disk-file desktop | PHONE TEST REQUIRED | XFCE and Onboard work from a PC disk file; internal storage stays untouched. |
| Internal install | DESTRUCTIVE — PHONE TEST REQUIRED | iOS is removed; Minimal Alpine boots from the internal NVMe. |
| Persistence | PHONE TEST REQUIRED | A test file survives a reboot into Linux. |
| Suspend/resume | PHONE TEST REQUIRED | If this fails, use cold boot or keep the device awake. |
| Charging/battery | PHONE TEST REQUIRED | Orchard lists charging as missing for D79; report the observed behavior. |
| Recovery to iOS | PHONE TEST REQUIRED | Latest signed IPSW restores through the documented recovery path. |

## Host-side physical-phone observations (2026-12-19)

These are non-destructive connection checks only. No boot gate is passed.

- The iPhone SE 2020 (`iPhone12,8`, D79AP, iOS 26.5 build 23F77) is connected
  to Wimblton on USB bus 3, port 1 and enumerates as `05ac:12a8` (normal iOS
  mode), serial prefix `CPID:8030`.
- `idevicepair validate` reports a valid pairing. `orchard devices` reports
  `normal` mode at location `3-1`, CPID `8030`, ECID recorded privately.
- The device is not in DFU mode (`05ac:1227` is absent), so the PC-only pwn
  trigger, RAM boot and disk-file boot have not been run yet.
- On this host the iPhone is attached to the ASM1142 xHCI controller
  `0000:03:00.0`, not to the first xHCI controller. This is why controller
  selection in `pc-trigger` was fixed before the first trigger attempt.

## Current verdict

**Not yet a proven working conversion.** Host-side development is in place and the phone is connected in normal iOS mode. The physical-phone boot column is still the gate. The erase step must stay blocked until the pwned-DFU, RAM and disk-file desktop gates are recorded as passed.

Record results with:

```sh
se2020-linux record <gate> pass|fail "what was observed"
```

The launcher stores them in `state/results.json`; only that file can unlock the destructive install.
