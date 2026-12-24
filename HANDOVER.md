# Handover — updated 2026-12-24 (cloud VM check), 2026-12-21 (cloud session) and 2026-12-22 (earlier notes)

## Update 2026-12-24 — physical Wimblton check failed; no phone visible

- The requested physical Wimblton check was performed first. Result: **this is not physical Wimblton**. The environment is a Cloud Hypervisor VM (`hostname ox58i08lkd`, `sys_vendor Cloud Hypervisor`, Ubuntu 24.04.5, kernel `7.0.0-38-generic`) in a container. `/sys/bus/usb` and `/dev/bus/usb` do not exist; `lsusb`, `lspci`, `ideviceinfo`, `idevicepair`, `orchard` and kernel headers are absent; `sudo` is blocked by `no_new_privs`.
- `python3 launcher/diag.py --device-only` returned `No Apple USB device`. `bash scripts/qualify-wimbledon.sh --no-build` reported `USB sysfs visible: no`, no xHCI controller and 20/20 simulated self-tests passed. No iPhone could be identified because no USB bus is visible. The report is under `logs/qualify-20261224-062816.{txt,json}` (gitignored).
- No module was loaded, no USB controller was reset, no exploit payload was sent, no phone storage was written and no gate was recorded. Safety gates were not edited.
- The local work was preserved: the current branch was fast-forwarded to PR #1 head `e697c404` (commit `e697c404ef4a2a6eca90ad38fc4340a0925c1c4e` on branch `freebuff/54f6348c2fe23fe2a34facdb`).
- **Still blocked on physical Wimblton:** live qualification with the iPhone attached, exact model/iOS confirmation via `ideviceinfo`, backup, signed IPSW lookup, DFU entry, PC-only trigger approval/run, RAM/disk-file desktop and internal-install gates. Every cloud task in the prior requests is already done; do not repeat it.
- **PC-only priority remains:** stock iOS 26.5 is the only verified working OS; Orchard Minimal Alpine is the best PC-adjacent native Linux candidate to test but D79 has never booted Linux and Orchard's access routes do not cover iOS 26.5. No public verified PC-only A13 trigger exists.

## Update 2026-12-21 — kernel build, audit, tests, qualification, GUI, live re-check

- **Kernel build environment:** `scripts/kernel-build-env.sh` (rootless) downloads
  pinned Ubuntu `7.0.0-38-generic` headers into `build/kernel-env/`, verifies
  SHA-256 and extracts with `dpkg-deb`. No apt/sudo/network assumptions beyond
  the Ubuntu archive.
- **Module:** `pc-trigger/se2020_xhci.ko` compiled against the isolated headers
  with `W=1`: 0 warnings, vermagic `7.0.0-38-generic`, 539,264 bytes. Payload
  headers match pinned upstream `479dbbf`; buffer bounds tested. Fixes and audit
  notes are in `docs/MODULE_AUDIT.md`. **Not loaded, no USB touched.**
- **Tests:** 57 Python unit tests pass; 20 simulated-device diagnostic
  scenarios pass; payload test and bounds pass. New tests cover capabilities,
  qualification reports, report path safety and expanded simulated USB devices.
- **New UX:** panel has capability split, one-click qualification, recovery
  instructions and a print stylesheet; visually tested in a cloud browser at
  1024 px and 390 px (no page overflow, no JS errors; qualification button and
  `/api/report` link verified). One-click utility: `bash
  scripts/qualify-wimbledon.sh` (or `se2020-linux qualify`, panel button,
  desktop entry). It writes `logs/qualify-*.txt` and `.json` with redacted
  diagnostics and recovery steps.
- **Live upstream re-check (2026-12-21):** Orchard tools v0.4.45 pin; D79 still
  "Tested by: Nobody yet"; D431 page contradicts the A13 bring-up page's
  "only N104"; Liter8 merged experimental tethered custom iOS 27.2.1 D79 port
  (needs RP2350, loses SEP/passcode/Touch ID/Home button, build now unsigned);
  signing is 27.3.1 (24C101) and 27.3 (24C69); no PC + USB-only A13 method.
- **Not done / physical only:** see `docs/OUTSTANDING.md`. Live diagnostics,
  DFU entry, trigger approval/run, RAM/disk/internal gates and any restore
  remain phone tests on Wimblton. No gate was recorded; iOS was not touched;
  no module was loaded; no payload was sent.
- **Safety:** `launcher/gates.py` and `launcher/state.py` were not weakened.

## 2026-12-22 (earlier session)

## Update 2026-12-22 (OS-independent objective)

- **Objective:** the most reliable, functional, independently usable OS for the
  iPhone SE 2020. No OS or desktop is required.
- **Answer from evidence:** stock iOS is the only option where everything works
  and boot is independent. Keep iOS 26.5 (verified) or update to signed
  iOS 27.3.1 (Apple-supported, one-way, not tested here). No alternative OS has
  a verified D79 boot. Orchard Minimal Alpine is the best Linux candidate to
  test, but it is untested on D79, needs an RP2350 board for pwned DFU, and
  Orchard's access routes do not cover iOS 26.5.
- **Added:** `launcher/options.py`, `se2020-linux options`, OS options section
  in the panel, read-only `ideviceinfo` query in `launcher/diag.py`,
  `scripts/qualify-host.sh` (`make qualify`), `docs/OS_OPTIONS.md`, updated
  `docs/RESEARCH.md`.
- **Tests:** 36 Python unit tests pass (9 new); payload test, py_compile,
  shell syntax, panel smoke test and release checksum pass.
- **Not done:** this session again ran in a Cloud Hypervisor VM (`eed4456uw9`)
  with no USB bus, no `ideviceinfo`, no `orchard` and no kernel headers. No live
  phone diagnostics ran. No module was loaded. No payload was sent. iOS was not
  touched. No gate was recorded.
- **Physical steps for the user on Wimblton (all read-only):**
  1. `make qualify` — runs diagnostics, compile check, host doctor and status;
     writes a redacted log under `logs/`. Expect `05ac:12a8`, controller
     `0000:03:00.0` (ASM1142 `1b21:1242`), and `iPhone12,8` / iOS 26.5 / 23F77
     from `ideviceinfo`.
  2. `se2020-linux options` — check the ranking and blockers.
  3. `se2020-linux panel` — view the OS options section.
  4. Back up the phone before any further step (`idevicebackup2`).
- **Decision needed:** keep iOS 26.5, or update to iOS 27.3.1 (one-way), or
  wait for Orchard to publish a D79 test and an iOS 26.5 access route. An
  Orchard install cannot proceed on this phone today without those.

# Handover — 2026-12-21

## State of the repository

- Base commit before this session: `b436b29`.
- This session adds read-only diagnostics, a unified graphical panel, research
  data and documentation. No phone gate was changed and no gate was recorded.
- All tests are host-only. No exploit payload was sent, no module was loaded, no
  controller was reset, and the iPhone was not modified.

## What was done safely in this session

1. **Audit** — read the full repository, 12-commit Git history, `pc-trigger`
   sources, payload math, payload headers, launcher, gates, recovery scripts,
   setup scripts, CI and pinned inputs.
2. **Research** — checked Legacy-iOS-Kit, `usbliter8`, untethered-a12-a13-
   surrealra1n, Orchard, Project Sandcastle, Dopamine, TrollStore, Taurine,
   Amethyst, ios.cfw.guide, ipsw.me and ASM1142/xHCI notes. See
   `docs/RESEARCH.md`.
3. **Code** — added `launcher/diag.py`, `launcher/panel.py`,
   `launcher/research.py`, `tests/unit/test_diag.py`; extended
   `launcher/se2020.py` (menu entries 12–16, CLI `diag`, `panel`, `guide`,
   `research`); updated `host/install-launcher.sh` and the desktop entry.
4. **Docs** — this file, `AGENTS.md`, `docs/RESEARCH.md`,
   `docs/COMPATIBILITY.md`, `docs/PC_ONLY_FEASIBILITY.md`,
   `docs/IOS_JAILBREAK.md`; updated README, STATUS, RECOVERY, TESTING, CHANGELOG,
   NOTICE, `deps.lock`, `tests/README.md`.

## What could NOT be done in this session

The session ran in a sandbox VM, not on the physical Zorin machine:

- Ubuntu 24.04.5, kernel `7.0.0-38-generic`, vendor `Cloud Hypervisor`.
- No `/sys/bus/usb`, no `/dev/bus/usb`, no `lsusb`, no `lspci`.
- No kernel headers, so `pc-trigger` could not be compiled and `make test` stops
  at the module step here (the Python tests and payload test pass).

So the live hardware diagnostics on Wimblton, the module build check and any
phone test still need to be run on Wimblton by the user.

## Test results from this session

| Check | Result |
| --- | --- |
| `python3 -m unittest discover -s tests/unit -v` | 27 tests pass (17 existing + 10 new) |
| Payload test built with gcc and run | `test_t8030: ok` (shellcode 1136 bytes, handler 148 bytes) |
| `python3 -m py_compile launcher/*.py scripts/dfu-guide.py` | pass |
| `make -C pc-trigger` (kernel module) | not run — no kernel headers in sandbox |
| `shellcheck` | not run — not installed in sandbox (CI runs it) |
| `scripts/package-release.sh` + checksum | checked before commit |

## Exact physical steps that need the user (Wimblton, phone attached)

All of these are read-only until step 6.

1. Open a terminal in the repository on Wimblton and run:
   ```sh
   python3 launcher/diag.py
   ```
   Expected for the phone in normal iOS mode: `Normal iOS mode (05ac:12a8)`,
   controller `0000:03:00.0` (`1b21:1242`, ASM1142), USB wiring/permission lines.
2. Run the build check (compiles only, never loads):
   ```sh
   python3 launcher/diag.py --build-check
   ```
   Expected: payload test `ok`, module `built` against `uname -r` headers.
3. Open the unified panel:
   ```sh
   se2020-linux panel
   ```
   Check the ten sections and the status labels. Then run the existing DFU guide
   from the DFU section (or `se2020-linux guide`).
4. Follow the guide to put the phone in **plain DFU**. The live monitor must show
   `DFU mode, not pwned (05ac:1227)` with no `PWND` tag:
   ```sh
   python3 launcher/diag.py --watch --wait-dfu
   ```
5. Decide whether to approve the experimental trigger. Before approving, read
   `docs/PC_ONLY_FEASIBILITY.md`. Risks: the trigger unbinds `xhci_hcd` on
   `0000:03:00.0` (other USB devices on that controller drop), a failed run can
   leave the phone in DFU until reboot, and the controller may reject short
   Setup Stage TRBs. Lowest-risk first try: `SE2020_XHCI_MODE=2 scripts/pwn.sh`
   (addresses the device only, sends no sequence).
6. **With explicit approval:** `scripts/pwn.sh`. Then confirm:
   ```sh
   lsusb -v -d 05ac:1227 | grep -E 'iSerial'
   ```
   Must show `CPID:8030` and `PWND:[usbliter8]`. Record:
   ```sh
   se2020-linux record pwned-dfu pass "CPID:8030 PWND:[usbliter8] on D79"
   ```
   If not observed: record `fail` and stop. Do not erase iOS.
7. Only after pwned DFU: `scripts/ram-test.sh` (RAM hardware-check), then record
   `ram-touch`, `ram-wifi`, `ram-storage` from real observations.

## Decisions for the user

- Path A needs approval for one controller takeover to test the trigger. If the
  trigger fails, the verified fallback is an RP2350 board; the user has excluded
  extra hardware for now, so the project stops there.
- Path B: leaving iOS 26.5 untouched is the only configuration that keeps App
  Store and all hardware today. A tethered downgrade would lose activation,
  Touch ID/passcode and the Home Button, and needs an RP2350 board. No action
  is recommended without the user changing that goal.
