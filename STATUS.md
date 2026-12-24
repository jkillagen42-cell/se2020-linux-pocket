# Status

**No physical-phone result is recorded yet.** Do not mark a phone-side item complete until the result is entered here with the date and the `STATUS.md` note from the launcher.

Legend:

- **HOST DEV COMPLETE** — implemented and checked on the host only, with no phone involved.
- **PHONE TEST REQUIRED** — cannot be completed without the physical iPhone SE 2020.
- **DESTRUCTIVE — PHONE TEST REQUIRED** — erases iOS or storage and must not run until the preceding gates pass.
- **EXPERIMENTAL** — implemented but not proven on hardware.
- **UNAVAILABLE** — blocked by upstream or platform limits today.

## Session on 2026-12-24 (cloud VM, not physical Wimblton)

- **Physical-host check failed:** this session ran on a Cloud Hypervisor VM (`hostname ox58i08lkd`, `sys_vendor Cloud Hypervisor`, Ubuntu 24.04.5, kernel `7.0.0-38-generic`). It is **not** physical Wimblton. There is no `/sys/bus/usb`, no `/dev/bus/usb`, no `lsusb`, `lspci`, `ideviceinfo`, `idevicepair`, `orchard` or kernel headers, and `sudo` is blocked by `no_new_privs`. This is a container, not the Zorin host.
- **Hardware qualification run (read-only):** `python3 launcher/diag.py --device-only` reported `none: No Apple USB device`. `bash scripts/qualify-wimbledon.sh --no-build` confirmed `USB sysfs visible: no`, no xHCI controller and no iPhone. The redacted report is saved at `logs/qualify-20261224-062816.txt` and `.json` (gitignored).
- **No connected iPhone was identified**, because no USB bus exists in this environment. The last physical observation remains the 2026-12-19 record: `iPhone12,8`, iOS 26.5 build 23F77, `05ac:12a8` on Wimblton controller `0000:03:00.0`.
- **Safe checks that did run:** 20/20 simulated USB/device self-tests passed; host doctor reported the VM tool and header gaps; OS ranking is unchanged (only leaving iOS 26.5 untouched is VERIFIED).
- **Safety:** no module was loaded, no USB reset was sent, no exploit payload was sent, no phone storage was written, no phone gate was recorded, and `launcher/gates.py` and `launcher/state.py` were unchanged. The local branch was fast-forwarded to PR #1 head `e697c404` with no local work lost.
- **Remaining blocker:** the live qualification, iPhone identification, DFU entry, trigger approval, RAM/disk/internal gates and restore still need the physical iPhone attached to Wimblton. See `docs/OUTSTANDING.md`.

## Work completed on 2026-12-21 (cloud session: kernel build, tests, qualification, GUI, live re-check)

- **Isolated kernel build environment:** `scripts/kernel-build-env.sh` (rootless) downloads the pinned Ubuntu `7.0.0-38-generic` headers packages from `deps.lock`, verifies both SHA-256 digests and extracts them under `build/kernel-env/`. It never uses `apt`, `sudo` or `/lib/modules`.
- **Kernel module compiled and audited:** `pc-trigger/se2020_xhci.ko` built against the isolated `7.0.0-38-generic` headers with `W=1`, 0 compiler warnings, vermagic matches. Payload headers match pinned usbliter8 commit `479dbbf` byte for byte. New buffer-bound tests pass. Fixes: `__printf` attribute, ring-capacity reservation before partial TRBs, correct `result` documentation. Audit: `docs/MODULE_AUDIT.md`. **The module was NOT loaded.**
- **Expanded simulated USB diagnostics tests:** `launcher/diag.py --self-test` runs 20 checks on temporary simulated sysfs trees (no hardware): every recovery PID, DFU vs pwned DFU (both CPID:8030 and exact tag), wrong CPID/tag, other Apple, non-Apple skipped, DFU preferred over iOS, multiple xHCI controllers, ASM1142 quirk, serial/ECID redaction. Fixed `--json --redact` to redact every USB serial, and made serial parsing case-insensitive. Unit tests now 57 (was 36).
- **Upstream OS alternatives re-verified live (2026-12-21):** Orchard tools is now **v0.4.45** (pin updated; install.sh digest unchanged); Orchard v0.4.5, D79 "Tested by: Nobody yet", routes.toml unchanged; D431 page records live backlight/battery tests, contradicting the A13 bring-up page's "only N104" statement; Omarchy A confirmed A7–A12 only; Nura has no D79 port; Ubuntu Touch excludes iPhone; Sandcastle is A10/A11 only; upstream Hoolock has no D79. Liter8 merged an **experimental tethered custom iOS 27.2.1 D79 port** (PR #46, 2026-12-21) with an upstream hardware run using RP2350; SEP/passcode/Touch ID/Home button unavailable; target 24B156 now unsigned. Signing: **27.3.1 (24C101) and 27.3 (24C69) signed; 27.2.1 and all 26.x unsigned**. Dopamine 3.0.13 covers 26.0–26.0.1 (3.0.5 added 26.1 betas), not 26.5. surrealra1n issue #226 has open A12/A13 tether failures.
- **Software-only investigation:** confirmed no PC + USB-only install/boot exists for A13. The `usbliter8` bug is in the DWC2 3-slot Setup ring; standard PC host controllers cannot emit sub-8-byte Setup packets. Elcomsoft lists usbliter8 as runs on a PC: NO; xHCI controller: NO; custom USB: YES. The only board-free idea is speculative host-reachable DFU research with no finding.
- **Graphical launcher improved and visually tested:** panel now has a capability split section (verified vs experimental), a one-click qualification section, static controls that survive polling, a recovery-instructions section, a print stylesheet and a horizontally scrollable ranking table. Tested in a cloud browser: qualification button worked, 20/20 self-tests, report link present, no console errors except favicon (fixed), mobile 390 px and desktop 1024 px have no horizontal page overflow. Screenshots: `repo/build/screenshots/` (build is gitignored).
- **One-click qualification:** `scripts/qualify-wimbledon.sh` + `launcher/qualify.py` + `se2020-linux qualify` + panel button + desktop entry. Read-only; writes redacted `logs/qualify-*.txt` and `.json` with comprehensive recovery instructions. `scripts/qualify-host.sh` forwards to it; `make qualify` updated.
- **Capability split:** new `launcher/capabilities.py`, `se2020-linux capabilities`, panel section and `docs/CAPABILITIES.md`. Only leaving iOS 26.5 untouched is physically VERIFIED (1 of 10).
- **Safety gates unchanged:** `launcher/gates.py` and `launcher/state.py` were not weakened; no gate was recorded; no module was loaded; no payload was sent; iOS was not touched.
- **Environment limit:** still a Cloud Hypervisor VM (Ubuntu 24.04.5, `7.0.0-38-generic`, no `/sys/bus/usb`, no `lsusb`, no `ideviceinfo`, no `orchard`, no `sudo`). Kernel compilation used rootless downloaded headers. Live phone diagnostics were NOT run. See `docs/OUTSTANDING.md` for the physical-only list.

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
| PC-only xHCI trigger source and unit tests | EXPERIMENTAL (host code) | Module compiles with W=1 and 0 warnings against isolated pinned 7.0.0-38 headers (2026-12-21). Payload headers match upstream 479dbbf; bounds tested. The xHCI transport is unverified on hardware; the lone Data Stage TRB for `reset_dma_buf` is an approximation. Never loaded. |
| Isolated kernel build environment | HOST DEV COMPLETE | `scripts/kernel-build-env.sh`, rootless pinned headers, SHA-256 verified, no apt or sudo. |
| Simulated USB diagnostics and self-tests | HOST DEV COMPLETE | 20 simulated scenarios pass; 57 Python unit tests pass. |
| One-click qualification utility | HOST DEV COMPLETE | `launcher/qualify.py`, `scripts/qualify-wimbledon.sh`, panel button, desktop entry; writes redacted report with recovery steps. Live Wimblton run outstanding. |
| Capability split (verified vs experimental) | HOST DEV COMPLETE | `launcher/capabilities.py`, panel section, `docs/CAPABILITIES.md`. Only iOS baseline is VERIFIED. |
| Launcher menu, gates and state file | HOST DEV COMPLETE | Unit-tested. The install action refuses to run without recorded gate results. |
| Read-only diagnostics (`launcher/diag.py`) | HOST DEV COMPLETE | Unit-tested with a fake sysfs tree. Live run on Wimblton is the next step. |
| Unified graphical panel (`launcher/panel.py`) | HOST DEV COMPLETE | Local web page; unit-tested state builder and sections. Visually checked in a cloud browser on 2026-12-21 at 1024 px and 390 px; qualification button and report link worked. |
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
