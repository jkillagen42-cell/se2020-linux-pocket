# Changelog

## Unreleased

- Change objective to the most reliable, functional, independently usable OS
  for the iPhone SE 2020. Add `launcher/options.py`, `se2020-linux options` and
  an OS options section in the panel with an evidence ranking of nine options
  (stock iOS first; no alternative OS verified on D79) and a lightweight-vs-
  desktop analysis. Add `docs/OS_OPTIONS.md`.
- Add read-only `ideviceinfo` firmware query to `launcher/diag.py` (model, iOS
  version, build, hardware model; serial/UDID/ECID never returned).
- Add `scripts/qualify-host.sh` and `make qualify` for read-only host and phone
  qualification with a redacted saved report.
- Update `docs/RESEARCH.md` with Orchard's D79 page, Orchard `routes.toml`
  (no access route for iOS 26.5 on t8030), Omarchy A, Nura, Ubuntu Touch,
  Android, Hoolock Linux, usbliter8-arctic and iOS 27.3.1 signing.
- Add `tests/unit/test_options.py` (9 tests).

- Add `launcher/diag.py`: read-only USB/host diagnostics that separate normal iOS
  mode, Recovery Mode, plain DFU and verified pwned DFU (`CPID:8030` +
  `PWND:[usbliter8]`), list xHCI controllers and quirks, check tools and udev
  rules, watch USB changes, and save redacted reports. Never sends USB requests.
- Add `launcher/panel.py`: unified graphical panel (local web page) with device
  information, host compatibility, DFU assistance, PC-only exploit readiness,
  native Linux development, iOS downgrade/jailbreak research, backup/recovery,
  hardware qualification, diagnostic logs and project status. Read-only toward
  the phone; has no destructive action.
- Add `launcher/research.py` and `docs/RESEARCH.md`, `docs/COMPATIBILITY.md`,
  `docs/PC_ONLY_FEASIBILITY.md`, `docs/IOS_JAILBREAK.md`, `AGENTS.md`,
  `HANDOVER.md` with dated sources and current upstream state.
- Extend `launcher/se2020.py` with `diag`, `panel`, `guide` and `research`
  commands and menu entries 12–16.
- Add `tests/unit/test_diag.py` (fake sysfs tree; 10 tests).
- Desktop entry now opens the panel; a separate entry keeps the terminal menu.
- No phone gate was changed or recorded; no hardware result is claimed.

- Initial host-side scaffold for the iPhone SE 2020 (D79/A13) Linux pocket computer.
- Added the Wimbledon/Zorin setup and dependency lock.
- Added the PC-only xHCI/usbliter8 T8030 trigger source and host unit tests.
- Added the action launcher, gate manager, XFCE/Onboard rootfs configuration,
  recovery scripts and release packaging.
- Select the xHCI controller that owns the Apple DFU device instead of the
  first xHCI controller, with a `bdf=` override.
- Support 64-byte xHCI contexts and write 64-bit xHCI registers high-dword
  first.
- Implement a best-effort T8030 `reset_dma_buf` via a lone Data Stage TRB
  instead of a no-op.
- Fix the host doctor and setup checks to recognize Zorin OS 18.2 instead of
  expecting Ubuntu's `VERSION_ID="24.04"`.
- Update the Orchard D79 firmware notes and record the non-destructive
  iPhone connection observation on Wimblton.
- Add `scripts/guide-dfu.sh` and `scripts/dfu-guide.py`: a graphical,
  non-destructive DFU guide with a manual Start button, 10-second preparation
  countdown, karaoke-style current/next actions, large countdown, progress bar,
  iPhone button diagram, spoken instructions, audible countdown cues, retry
  button and live USB detection. The screen-black step advances on USB change.
  It does not use `ideviceenterrecovery`, which iOS 26.5 refused.
- Physical-phone boot tests are still required; see `STATUS.md`.
