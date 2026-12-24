# Outstanding tasks — physical hardware only

Updated 2026-12-24. A follow-up session attempted the live qualification but ran on a Cloud Hypervisor VM (`ox58i08lkd`), not physical Wimblton: no USB bus, no `/sys/bus/usb`, no `/dev/bus/usb`, no `lsusb`/`ideviceinfo`/`orchard` and no kernel headers. `launcher/diag.py --device-only` and `scripts/qualify-wimbledon.sh --no-build` reported no Apple USB device, and 20/20 simulated self-tests passed. No module was loaded, no payload was sent and no gate was recorded. Every item below is still open and still needs the physical Wimblton host.

Updated 2026-12-21. Every cloud-compatible task in the current request is done.
The items below genuinely need the physical iPhone SE 2020 plus Wimblton and a
USB cable. None of them can be completed from a cloud VM, and no cloud test,
simulated sysfs tree, compile check or CI run substitutes for them.

## A. Requires the iPhone attached to Wimblton (read-only first)

1. **Live qualification run** — on Wimblton run:
   ```sh
   bash scripts/qualify-wimbledon.sh
   ```
   Expected for the phone in normal iOS mode: `05ac:12a8`, controller
   `0000:03:00.0` (`1b21:1242`, ASM1142), `iPhone12,8` / iOS 26.5 build `23F77`
   from `ideviceinfo`. Confirm the redacted report under `logs/` and that the
   host doctor passes. This is the only step that reads the real USB bus.
2. **Check `ideviceinfo` field query** — confirm the whitelisted fields appear
   (`ProductType`, `ProductVersion`, `BuildVersion`, `HardwareModel`), and no
   serial, UDID or ECID is printed.
3. **Backup** — `idevicebackup2 backup --full <private-folder>`; check completion.
4. **Verify signed IPSW lookup** — `scripts/recover-ios.sh` (stop at the
   confirmation prompt) should resolve iOS 27.3.1 (24C101) or 27.3 (24C69). It
   must not restore without confirmation.

## B. Requires the physical iPhone in DFU (and an approval decision)

5. **DFU entry** — `se2020-linux guide`, then confirm plain DFU (`05ac:1227`) via
   `python3 launcher/diag.py --watch --wait-dfu`.
6. **PC-only trigger test (requires explicit approval)** — first
   `SE2020_XHCI_MODE=2 scripts/pwn.sh` (address only), then mode 0. Confirm
   `lsusb -v -d 05ac:1227` shows `CPID:8030` and `PWND:[usbliter8]`, then record:
   ```sh
   se2020-linux record pwned-dfu pass "CPID:8030 PWND:[usbliter8] on D79"
   ```
   If absent, record `fail` and stop. Do not erase iOS.
7. **Orchard RAM hardware-check** — `scripts/ram-test.sh` from pwned DFU; record
   `ram-touch`, `ram-wifi`, `ram-storage` separately from real observations.
8. **Disk-file XFCE desktop** — `scripts/disk-test.sh`, `scripts/provision-desktop.sh`,
   `se2020-desktop-start`; record `disk-desktop` only if touch, Onboard, file
   manager and Wi-Fi work without erasing internal storage.

## C. Destructive / post-install (only after gates 1–8 pass)

9. **Internal install** — `scripts/install-internal.sh` erases iOS 26.5. It stays
   gated by `launcher/gates.py` until the five install gates are recorded pass.
10. **Post-install gates** — `cold-boot`, `persistence`, `suspend`, `charging`,
    `recovery-ios`; record only observed results. Charging, GPU, sound, camera
    and rotation are listed as missing for D79 by Orchard.

## D. Requires extra hardware (excluded by current rules)

11. **Any verified Path B route or verified pwned DFU** — every public A13
    route (Legacy-iOS-Kit, usbliter8-arctic, Orchard, Liter8, doublera1n)
    needs an RP2350 board. Without buying one, only the experimental PC-only
    trigger remains, and it stops at item 6 if it fails.
12. **Liter8 D79 custom iOS test** — upstream reports a hardware run with an
    RP2350 board; reproducing it needs that board and an Apple signing ticket
    for a currently signed build. It is not produced or driven by this repo.

## E. Upstream blockers (no local action possible)

13. Orchard install beside iOS 26.5 — `routes.toml` has no `t8030` access route
    for iOS 26.5 (only 12.0–13.7 and 15.0–18.7.1 / 26.0–26.0.1). Wait for
    upstream or change iOS version (one-way).
14. Orchard D79 Linux bring-up — D79 has never booted Linux. Wait for an
    upstream D79 test report.
15. Jailbreak iOS 26.5 on A13 — no public jailbreak covers 26.5 or 27.x.

## Done in the cloud (for contrast)

- Isolated rootless kernel headers + module compile (W=1 clean) and audit.
- 57 Python unit tests + 20 simulated-device diagnostic scenarios + payload
  bound tests; payload headers verified against pinned upstream commit.
- Live upstream re-verification of all OS alternatives; software-only boot
  investigation; documentation updated.
- Improved graphical panel visually checked in a cloud browser at 1024 px and
  390 px; one-click qualification utility with recovery report; capability split.
- Safety gates unchanged; no module loaded; no phone writes.
