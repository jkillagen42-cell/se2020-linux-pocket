# Status

**No physical-phone result is recorded yet.** Do not mark a phone-side item complete until the result is entered here with the date and the `STATUS.md` note from the launcher.

Legend:

- **HOST DEV COMPLETE** — implemented and checked on the host only, with no phone involved.
- **PHONE TEST REQUIRED** — cannot be completed without the physical iPhone SE 2020.
- **DESTRUCTIVE — PHONE TEST REQUIRED** — erases iOS or storage and must not run until the preceding gates pass.
- **EXPERIMENTAL** — implemented but not proven on hardware.
- **UNAVAILABLE** — blocked by upstream or platform limits today.

## Work completed on 2026-12-22 (OS-independent objective)

- Objective changed from "Linux first" to "the most reliable, functional and independently usable OS for this phone". Both paths are kept separate.
- Added `launcher/options.py`, `se2020-linux options` and the first panel section: nine OS candidates ranked by evidence for boot, touch, charging, networking, applications, performance, independent boot and recoverability. Current stock iOS ranks first; no alternative OS has a verified D79 boot.
- Added a read-only `ideviceinfo` query to `launcher/diag.py` for exact model, iOS version, build and hardware model (whitelisted fields only; serial, UDID and ECID are never returned).
- Added `scripts/qualify-host.sh` and `make qualify`: read-only diagnostics, compile check, host doctor and status, saved under `logs/` with redaction.
- New `docs/OS_OPTIONS.md`; updated `docs/RESEARCH.md` with the Orchard D79 page, Orchard `routes.toml`, Omarchy A, Nura (renamed postmarketOS), Ubuntu Touch, Android, Hoolock Linux, `usbliter8-arctic` and iOS 27.3.1 signing.
- New blocker derived from upstream: Orchard's access routes do not cover iOS 26.5 on `t8030`, so the installer's "make room" step is expected to fail until a route is added.

**Environment limit again:** this session also ran in a Cloud Hypervisor sandbox VM (hostname `eed4456uw9`, Ubuntu 24.04.5, kernel `7.0.0-38-generic`, 4 GB RAM, no `/sys/bus/usb`, no `lsusb`, no `lspci`, no `ideviceinfo`, no `orchard`, no kernel headers). **The physical iPhone was not visible. Live diagnostics on Wimblton were NOT run again.** The module was NOT compiled. No payload was sent, no module was loaded and no phone state changed.

## Work completed on 2026-12-21

- Technical audit of the repository, Git history, `pc-trigger` sources, launcher, gates, recovery scripts and pinned inputs.
- External research with source URLs and dates (`docs/RESEARCH.md`).
- Read-only diagnostics module `launcher/diag.py`: distinguishes normal iOS mode, Recovery Mode, plain DFU and verified pwned DFU (`CPID:8030` + `PWND:[usbliter8]`); reports USB controller, device node permissions, tools, udev rules and build status; live `--watch`/`--wait-dfu` mode.
- Unified graphical panel `launcher/panel.py` with all ten requested sections and clear status labels. Read-only toward the phone; no destructive action exists in the panel.
- Documentation set: `AGENTS.md`, `HANDOVER.md`, `docs/RESEARCH.md`, `docs/COMPATIBILITY.md`, `docs/PC_ONLY_FEASIBILITY.md`, `docs/IOS_JAILBREAK.md`, plus updates to README, STATUS, RECOVERY, TESTING, NOTICE and `deps.lock`.
- Unit tests: 27 Python tests pass; payload test (1136-byte shellcode, 148-byte handler, payload math, FNV-1a) passes; Python byte-compilation passes.

**Environment limit for that session:** the session ran in a sandbox VM (Ubuntu 24.04.5, kernel `7.0.0-38-generic`, Cloud Hypervisor) with no `/sys/bus/usb`, no `/dev/bus/usb`, no `lsusb`, no `lspci` and no kernel headers. The physical iPhone was not visible there. Therefore:

- **Live hardware diagnostics on Wimblton were NOT run.** They are built and tested against a fake sysfs tree only.
- **The kernel module was NOT compiled** in that session (no headers). The payload test was compiled and run with gcc.
- **No exploit payload was sent. No module was loaded. No USB controller was reset. iOS was not touched.**

## Host development (host-only, no phone)

| Area | State | Notes |
| --- | --- | --- |
| Repository scaffold, docs and packaging | HOST DEV COMPLETE | Source archive and checksums are produced on the host. |
| Zorin 18.2 dependency setup | HOST DEV COMPLETE | `host/setup-wimbledon.sh`; no phone writes. Not re-run in the 2026-12-21 sandbox. |
| PC-only xHCI trigger source and unit tests | EXPERIMENTAL (host code) | Compiles only. The payload test passes. The module compile was not checked on 2026-12-21 (no headers in the sandbox). The xHCI transport is unverified on hardware; the lone Data Stage TRB for `reset_dma_buf` is an approximation. |
| Launcher menu, gates and state file | HOST DEV COMPLETE | Unit-tested. The install action refuses to run without recorded gate results. |
| Read-only diagnostics (`launcher/diag.py`) | HOST DEV COMPLETE | Unit-tested with a fake sysfs tree. Live run on Wimblton is the next step. |
| Unified graphical panel (`launcher/panel.py`) | HOST DEV COMPLETE | Local web page; unit-tested state builder and sections. Not viewed in a browser during the session. |
| Graphical DFU guide | HOST DEV COMPLETE | Unit-tested; live USB detection reads sysfs. |
| XFCE + Onboard rootfs configuration | HOST DEV COMPLETE | Files are staged for installation; not yet tested on the phone. |
| Recovery scripts and instructions | HOST DEV COMPLETE | Instructions only; restore/recovery is a phone test. |
| Path B downgrade/jailbreak automation | UNAVAILABLE | Blocked: no jailbreak for iOS 26.5 on A13; the only downgrade needs RP2350 hardware and loses features. Research only. |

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

## OS options (evidence ranking, 2026-12-22)

- **Stock iOS (installed 26.5, or signed 27.3.1):** the only option with every
  feature working and independent boot. Keeping 26.5 is verified; updating to
  27.3.1 is supported by Apple but not tested here, and is one-way.
- **Orchard Minimal Alpine:** EXPERIMENTAL, blocked. Untested on D79, needs an
  RP2350 board for pwned DFU, tethered boot, no access route for iOS 26.5.
- **Orchard Omarchy A:** EXPERIMENTAL, blocked, heavier and A13 not confirmed.
- **Tethered iOS jailbreak/downgrade:** REQUIRES RP2350 HARDWARE; loses activation,
  Touch ID/passcode and Home Button on D79.
- **postmarketOS/Nura, Ubuntu Touch, Android, Hoolock upstream:** UNAVAILABLE.

Details: `docs/OS_OPTIONS.md`.

## Development paths

- **Path A (native Linux):** EXPERIMENTAL / AWAITING PHYSICAL TEST. Buildable
  host code and Orchard D79 data exist. D79 has never booted Linux. The
  PC-only trigger has no public verified success.
- **Path B (retain iOS):** UNAVAILABLE on iOS 26.5 in place. The tethered
  downgrade route is EXPERIMENTAL, requires an RP2350 board, and loses App
  Store activation, Touch ID/passcode and the Home Button on D79.

## Current verdict

**Not yet a proven working conversion.** Host-side development is in place and
the phone was last seen connected in normal iOS mode. The physical-phone boot
column is still the gate. The erase step must stay blocked until the pwned-DFU,
RAM and disk-file desktop gates are recorded as passed.

Record results with:

```sh
se2020-linux record <gate> pass|fail "what was observed"
```

The launcher stores them in `state/results.json`; only that file can unlock the destructive install.
