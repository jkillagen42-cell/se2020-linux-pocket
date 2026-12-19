# Changelog

## Unreleased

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
