# Research record — updated 2026-12-21 (live re-check; earlier notes dated 2026-12-22 in this session log)

This file records external research for the OS-independent objective and both
development paths. It is not a
hardware result. Sources were checked on 2026-12-21; upstream projects change,
so re-check before relying on a version or a support claim.

## Summary

| Question | Answer on 2026-12-21 |
| --- | --- |
| Is there a verified PC-only (no extra hardware) A13 pwn for iPhone SE 2020? | **No.** No public, independently verified PC-only or xHCI-only `usbliter8` success was found. |
| Does the published `usbliter8` need extra hardware? | **Yes.** It uses an RP2350 board as a programmable USB host. |
| Does `checkm8` work on A13? | **No.** It covers A5–A11. `checkra1n` excludes A12/A13. |
| Can iOS 26.5 be jailbroken on A13? | **No current jailbreak covers iOS 26.5.** Dopamine covers up to 26.0.1 (and 26.1 betas) on A13. |
| Is iOS 26.5 signed? | **No.** Live check 2026-12-21: iPhone12,8 signs **iOS 27.3.1 (24C101)** and **iOS 27.3 (24C69)**. iOS 27.2.1 (24B156) and all 26.x builds are unsigned. |
| Can iPhone SE 2020 run native Linux? | Orchard lists D79 as installable but "Tested by: Nobody yet"; D79 has never booted Linux. The A13 bring-up page (state 2026-12-15) says only iPhone 11 (N104) booted, but Orchard's D431 page records live backlight/battery tests, so that page may be stale. No D79 Linux or Android boot result exists. |
| Can blob-based downgrade return to iOS 26.5? | **No.** On A12 and newer, SEP and baseband must be signed at restore time. Futurerestore is not a viable lane. |

## Upstream projects

### Legacy-iOS-Kit (LukeZGD)

- Repository: <https://github.com/LukeZGD/Legacy-iOS-Kit> — GPL-3.0. About 1,854 commits.
- Release `Latest-v26.12.32`, asset updated 2026-12-17.
- Wiki “A12 A13 Tethered” (last edited 2026-11-22): lists **iPhone SE 2020**; A13 versions **iOS 13.4 → 16.6.1**. The `a12a13` module is based on `surrealra1n`.
- The wiki says plainly: “This is a tethered restore/downgrade. You will need a PC/Mac and a usbliter8-compatible board to pwn the device and boot iOS after every reboot.” Boot is “Just Boot”.
- Wiki “usbliter8”: recommended hardware is a USB-A RP2350 board and a Lightning-to-USB-A cable. UF2 files come from a separate keys release.
- Device data: `iphone12c`/`d79` in `resources/modules/a12a13.sh`.
- Result for this project: **Path B only, and it needs extra hardware. It cannot install iOS 26.5 or return to 26.5.**

### usbliter8

- Pinned source used by this repository: `JoshAtticus/usbliter8` commit `479dbbf4ad80e4a454e0779d1b4d1ec5eb0d7bd5` (see `deps.lock`).
- The original `prdgmshift/usbliter8` repository was removed after a July 2026 US court order. No licence file was published there. This repository therefore does not assume a licence for copied upstream source; `NOTICE` records the attribution and the open question.
- The public README says the exploit uses a low-level USB controller bug and that “default Mac/PC USB stack can't normally reach it”, which is why an RP2350 microcontroller board is used.
- Tested boards per the public README: Waveshare RP2350 USB-A/Zero, Pimoroni TINY2350, Raspberry Pi Pico 2. RP2040 is unstable and does not work for A13.
- The exploit gives `PWND:[usbliter8]` DFU, a production-mode demote and boot of an unsigned iBoot on A13. It does not defeat SEP or user data protection.
- Result: **hardware required. Not PC-only.**

### untethered-a12-a13-surrealra1n (tnix100)

- Repository: <https://github.com/tnix100/untethered-a12-a13-surrealra1n> — Apache-2.0. Created 2026-10-22, about 651 commits. Fork of `pwnerblu/surrealra1n` (Apache-2.0).
- README: “adds support for untethered A12 and A13 downgrades. Note: This is EXTREMELY EXPERIMENTAL.” iOS 13.4–15.x; iOS 13 works only on A13.
- The only untethered downgrade reported as tested is iOS 15.2.1 on iPhone 11 Pro Max. No iPhone SE 2020 test claim.
- The pwn and install step still uses the `usbliter8` chain, so the RP2350 board is still needed at least once.
- Result: **experimental, no D79 proof, still needs hardware for the pwn step.**

### Orchard Linux

- Repositories: <https://github.com/OrchardLinux/orchard> (GPL-2.0-or-later) and <https://github.com/OrchardLinux/tools>. Orchard repo created 2026-10-25, about 2,563 commits.
- D79 device page (`docs/devices/d79.md`): Installs: yes. Chip A13/T8030, `iPhone12,8`. Display/touch/backlight/storage: “should work”. GPU: no. Touch ID: no.
- Compatibility table: iPhone SE (2020) — Installs “?”, GPU no, Touch “?”, “Tested by –”.
- Bring-up notes (`docs/bring-up/a13.md`, state on 2026-12-15): Orchard builds for the four A13 iPhones and iPad 9. **iPhone 11 (N104) booted into RAM hardware-check over `usbliter8`. The remaining A13 boards have not started yet.** D79 iBSS (18.6.2/22G100) is patched at 8 places and “never booted on a device”.
- Kernel in the notes: `7.3.0-rc1-orchard-apple-16k`.
- Every A13 entry is `usbliter8`. The installer requires pwned DFU from a board.
- Result: **Path A is buildable and listed, but D79 boot is unproven and the entry needs pwned DFU.**

### Project Sandcastle

- Repository: <https://github.com/corellium/projectsandcastle> — GPL-2.0. About 11 commits, last activity 2020.
- CPU support is “Yes” only for iPhone 7 / 7+ / iPod touch 7G. No A12/A13 support. Uses checkm8/pongoOS.
- Result: **not relevant to A13.**

### Jailbreaks and package managers

| Project | Latest seen | Licence | A13 / iOS support | Extra hardware |
| --- | --- | --- | --- | --- |
| Dopamine (`opa334/Dopamine`) | 3.0.13 (2026-11-03) | MIT | A13: iOS 17.4–18.7.1, 26.0–26.0.1 (26.1 beta 1–3). **Not 26.5.** | No |
| TrollStore (`opa334/TrollStore`) | 2.1.1 (2026-04) | — | iOS 14.0b2–16.6.1, 16.7 RC, 17.0 only. Not iOS 18/26. | No |
| Taurine (`Odyssey-Team/Taurine`) | 1.1.7-3 (2023-09) | — | iOS 14.0–14.8.1 only. | No |
| Amethyst (`staturnzz/amethyst`) | v1.1 (2026-10-12) | MIT | iOS 12.0–13.7 (Trigon for A12/A13). | No, but needs a downgrade first |

`ios.cfw.guide` pages checked: `installing-dopamine`, `faq`, `installing-amethyst`,
`get-started/select-iphone`. The FAQ states the latest jailbreakable version for
A13 is iOS 26.0.1 via Dopamine. The device-selector page showed a stale
“iOS 17.0” entry for iPhone SE 2nd generation; the FAQ and the Dopamine release
notes were treated as authoritative.

### Known issues after a tethered A12/A13 downgrade

From the surrealra1n / pwnerblu known-issues wiki and the A12–A13 tether notes:

- Passcode or Touch ID triggers a SEP panic on current-SEP devices; the wiki says this will not be fixed.
- iOS 14–15 do not activate with current 18.x/26.x SEP.
- Home Button does not work on iOS 13 and 15.
- iPhone SE 2nd generation is listed as 13.4.1–16.6.1 tether-only.

## Update 2026-12-22 — operating-system survey

The objective is now the most reliable, functional OS for this phone. The full
ranking and analysis are in `docs/OS_OPTIONS.md`; new facts found on 2026-12-22:

- **Orchard D79 device page** (<https://orchardlinux.org/devices/iphone-se-2020/>):
  *"Linux should install on the iPhone SE (2020) with Orchard, next to iOS."*
  *"Should work, untested: everything it needs to install is in place, and nobody
  has tried it on this model yet."* *"Should work: touch, Wi-Fi, Bluetooth and
  sleep. Not yet: GPU, sound, microphone, camera, charging and rotation."*
  *"Starts with `ibss`. Status: should install, untested."* The installer offered
  is Omarchy A or Minimal Alpine.
- **Orchard access routes** (`routes.toml`, checked 2026-12-22): the only access
  routes that fit `t8030` are `amethyst` (iOS 12.0–13.7) and `dopamine`
  (iOS 15.0–18.7.1 and 26.0–26.0.1). iOS 26.5 is not covered, so Orchard's
  "make room" step has no route on a stock iOS 26.5 D79 today. Derived from
  upstream files; not yet run on the phone.
- **Orchard releases**: Orchard 0.4.5 (2026-12-15) records the first verified
  Orchard boot on iPhone 11 (N104) over usbliter8. No A13 bring-up news after
  2026-12-15 was found; dev/nightly builds run to 2026-12-18.
- **Omarchy A** (<https://github.com/OrchardLinux/omarchy-a>): Arch Linux ARM +
  Omarchy touch desktop, Orchard's own project. Releases 0.6.2 (2026-12-14)
  and dev-20261218.1615 (2026-12-18). README lists confirmed installs on A7–A12;
  **A13 is not in the confirmed list**.
- **postmarketOS was renamed Nura** on 2026-09-27
  (<https://postmarketos.org/blog/2026/09/27/nura-rename/>). Only an Apple
  iPhone 11 (N104) page exists in testing state (USB networking and internal
  storage work; touch, Wi-Fi, audio, camera, modem and FDE broken; needs an
  RP2350 and custom Hoolock forks). No iPhone SE 2020 / D79 page exists.
- **Ubuntu Touch**: UBports states it cannot be installed on an iPhone
  (<https://ubports.com/switch-to-ubuntu-touch>, 2026-11-06).
- **Android**: Project Sandcastle supports only iPhone 7 / 7+ / iPod touch 7G,
  last active 2020, built on checkm8 (A5–A11).
- **Hoolock Linux**: upstream supports A7–A11 and T2 only. A13 lives in
  experimental forks (`yhavry`, `warp32767`) used by Orchard and Nura.
- **Tethered iOS jailbreak**: `usbliter8-arctic` (MIT, created 2026-08-12,
  Linux/macOS/Windows host, RP2350 required) lists iPhone SE 2 (`d79ap`,
  `kernelcache.release.iphone12c`) as a device, but verified kernel offsets exist
  only for iPhone 11 Pro and iPhone 11. No verified SE 2 offsets yet. No public
  jailbreak covers iOS 27.
- **Signing on 2026-12-21/22**: iPhone12,8 signs **iOS 27.3.1 (24C101,
  2026-12-21)** and iOS 27.3 (24C69, 2026-12-14). All 26.x builds are unsigned.
  Apple lists iOS 27 for iPhone SE (2nd generation). Updating from 26.5 is
  one-way. No jailbreak covers iOS 27.x.

### Additional sources for the 2026-12-22 update

- <https://orchardlinux.org/devices/iphone-se-2020/>
- <https://raw.githubusercontent.com/OrchardLinux/orchard/main/routes.toml>
- <https://github.com/OrchardLinux/omarchy-a>
- <https://postmarketos.org/blog/2026/09/27/nura-rename/>
- <https://wiki.nura.eco/wiki/Apple_iPhone_11_(apple-n104)>
- <https://ubports.com/switch-to-ubuntu-touch>
- <https://projectsandcastle.org/status>
- <https://theapplewiki.com/wiki/Hoolock_Linux>
- <https://github.com/kaffeindecaf/usbliter8-arctic>
- <https://support.apple.com/en-us/128058>
- <https://api.ipsw.me/v4/device/iPhone12,8?type=ipsw>

## Live upstream re-check — 2026-12-21

All claims below were re-checked against primary upstream pages/APIs on
2026-12-21 (current date):

- **Orchard tools:** latest release is **v0.4.45** (published
  2026-12-21T18:56:03Z). `install.sh` SHA-256 is unchanged from v0.4.30; the
  Linux binary digests changed and `deps.lock` is updated. `SHA256SUMS` from the
  release was the source.
- **Orchard orchard:** latest release still **v0.4.5** (2026-12-14).
- **Orchard D79:** `docs/devices/d79.md` says “Tested by: Nobody yet”;
  `devices/d79/device.toml` says “Nothing here has run on this board with
  Orchard.” Public site says “Should work, untested”.
- **Orchard A13 bring-up contradiction:** `docs/bring-up/a13.md` (state
  2026-12-15) says N104 is the only started/booted A13 board, but the current
  `docs/devices/d431.md` records live backlight (0→2047) and battery telemetry
  from 2026-12-09, and `devices/d431/device.toml` credits kernel work. The D79
  result is unchanged: never booted. Treat the bring-up page as possibly stale.
- **Orchard `routes.toml`:** `t8030` access routes remain `amethyst` 12.0–13.7
  and `dopamine` 15.0–18.7.1 plus 26.0–26.0.1. No 26.5 route. `boot.ibss`
  includes `t8030` via usbliter8.
- **Omarchy A:** README says installs confirmed on A7, A8, A8X, A9, A9X, A10,
  A10X, A11 and A12. A13 is not confirmed.
- **Nura (renamed from postmarketOS 2026-09-27):** only an Apple iPhone 11
  (`apple-n104`) testing page; its device package is not in the repositories.
  No D79 page. The generic iDevice port is checkm8-based A7–A11/T2.
- **Ubuntu Touch:** UBports says it cannot be installed on an iPhone.
- **Project Sandcastle:** status page still supports only iPhone 7 / 7+ / iPod
  touch 7G; no A13 column or boot.
- **Hoolock Linux:** upstream is A7–A11/T2. `yhavry` and `warp32767` `t8030`
  branches exist; yhavry's A13 feature page tracks iPhone 11 Pro (D421) only.
  `HODAKdev/linux-idevice` has a `t8030-d79.dtb` but no D79 run report.
- **Legacy-iOS-Kit A12/A13 tethered:** D79 supported for iOS 13.4–16.6.1,
  tethered with an RP2350 board on every boot. Current wiki notes: iOS 13 SEP
  partially incompatible / assistive Home button unavailable; iOS 14–15
  passcode/Touch ID fail; iOS 16 passcode/Touch ID fail and Home button does
  not work, activation is documented normal. Upstream
  `pwnerblu/surrealra1n` incident wiki says Home Button does not work on SE2,
  passcode causes SEP panic, and iOS 14.0–15.x do not activate. Open issue #226
  reports current A12/A13 tether failures.
- **Liter8 (new D79 result):** PR #46 “iPhone SE 2nd generation (d79ap):
  experimental support for iOS 27.2.1 (24B156)” merged 2026-12-21T20:29:18Z.
  Run record reports Waveshare RP2350 USB-A, erase restore with APTicket, SSH,
  normal boot to Setup and repeat boot after power-off. SEP, passcode, Touch ID
  and physical Home Button unavailable; AssistiveTouch auto-enabled. The target
  27.2.1 is now unsigned for fresh restores. This is tethered modified iOS, not
  Linux/Android, and is not produced or tested by this project.
- **doublera1n (34306):** README lists iPhone SE 2 (`d79ap`) as a requirement
  but states “Only iPhone 11 Pro on 27.2 (24B119) has booted so far.” Needs
  RP2350. No D79 boot evidence.
- **usbliter8 mechanism (Elcomsoft / public mirror):** the bug is in the DWC2
  3-slot Setup ring; sub-8-byte Setup packets step the DMA pointer backwards.
  Elcomsoft's table: runs on a PC NO; runs with a USB controller NO; custom USB
  implementation YES. Tested boards: Waveshare RP2350 USB-A/Zero, Pimoroni
  TINY2350, Raspberry Pi Pico 2. RP2040 does not work for A13.
- **Board-free research:** `xanstomper/coreprobe` docs/PICOLESS-BFU.md names only
  speculative host-reachable DFU bug research; nothing found.
- **Dopamine:** latest 3.0.13 (2026-11-03); README supports A13 iOS 15.0–18.7.1
  and 26.0–26.0.1; 3.0.5 release enabled 26.1 beta 1–3 on A12/A13. No 26.5.
- **ipsw.me:** signed for iPhone12,8 on 2026-12-21 are iOS 27.3.1 (24C101)
  and iOS 27.3 (24C69); 27.2.1 and all 26.x are unsigned.
- **Project Cascadia A13:** current README/Quickstart supports iPhone 11
  (n104ap) only; not 11 Pro/Max or other A13 devices.
- **No PC + USB-only installation or boot method exists for D79 as of
  2026-12-21.** The only board-free idea is unproven research; every public
  working A13 route requires an RP2350 board.

## Sources

- <https://github.com/LukeZGD/Legacy-iOS-Kit>
- <https://github.com/LukeZGD/Legacy-iOS-Kit/wiki/A12-A13-Tethered>
- <https://github.com/LukeZGD/Legacy-iOS-Kit/wiki/usbliter8>
- <https://github.com/tnix100/untethered-a12-a13-surrealra1n>
- <https://github.com/pwnerblu/surrealra1n/wiki/Known-Issues-with-%2Asome%2A-tethered-downgrades>
- <https://ios.cfw.guide/installing-dopamine>
- <https://ios.cfw.guide/faq>
- <https://github.com/opa334/Dopamine/releases>
- <https://github.com/opa334/TrollStore/releases>
- <https://github.com/Odyssey-Team/Taurine/releases>
- <https://github.com/staturnzz/amethyst>
- <https://github.com/OrchardLinux/orchard/blob/main/docs/devices/d79.md>
- <https://github.com/OrchardLinux/orchard/blob/main/docs/bring-up/a13.md>
- <https://github.com/corellium/projectsandcastle>
- <https://ipsw.me/iPhone12,8>
- <https://github.com/Elcomsoft/usbliter8>
- <https://blog.elcomsoft.com/2026/07/a12-usbliter8-bootrom-sigpatches>
- <https://github.com/Xplo8E/Liter8/pull/46>
- <https://github.com/Xplo8E/Liter8/blob/main/docs/runs/IOS_27_2_24B156_D79AP_SE2020.md>
- <https://github.com/34306/doublera1n>
- <https://github.com/pwnerblu/surrealra1n/issues/226>
- <https://github.com/OrchardLinux/tools/releases/tag/v0.4.45>
- <https://raw.githubusercontent.com/OrchardLinux/orchard/main/docs/devices/d431.md>
- <https://raw.githubusercontent.com/xanstomper/coreprobe/main/docs/PICOLESS-BFU.md>
