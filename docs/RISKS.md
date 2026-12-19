# Risks and known limits

- **Tethered boot:** every cold boot needs Wimbledon and the USB cable. Sleep or
  suspend is the only way to avoid re-running the PC trigger; test suspend first.
- **PC-only trigger is experimental:** no public PC-only A13 `usbliter8` success
  is assumed here. The first gate is observed `PWND:[usbliter8]` on the phone.
- **D79 is not the tested A13 board:** Orchard and Project Cascadia have tested
  the A13 route on other boards. D79 touch, Wi-Fi and storage are untested.
- **No RP2350 fallback in the plan:** if the xHCI trigger cannot pwn, the plan
  stops rather than buying another board. A later decision may add an RP2350.
- **Erase is irreversible:** iOS 26.5 is no longer the current signed build.
  Restoring gives a newer iOS; it is not a return to 26.5 unless blobs were saved.
- **CPU desktop:** Orchard lists GPU desktop, native display, audio, camera,
  charging and backlight as missing for D79. The chosen desktop is XFCE on
  Minimal Alpine with CPU rendering.
- **No Kernel/UEFI secure boot story:** using a custom kernel or changing the
  root of trust is outside this repository; use Orchard's published runtime.
- **Hardware risk:** unsigned boot-chain work can leave a device in DFU or
  recovery. Back up user data and keep the recovery instructions available.
- **Cable quality:** use a known USB data cable, not a charge-only cable. A
  direct USB 2.0-capable port is preferred for the pwned-DFU step.
