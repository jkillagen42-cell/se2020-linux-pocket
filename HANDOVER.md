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
