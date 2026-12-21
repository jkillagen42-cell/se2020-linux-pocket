# Operating-system options for the iPhone SE 2020 (D79/A13)

Objective: the most reliable, functional and independently usable operating
system for this phone. Evidence checked 2026-12-21 and 2026-12-22. Details and
URLs are in `docs/RESEARCH.md`.

## Conclusion

**The most reliable candidate supported by evidence today is to keep the
installed iOS 26.5 unchanged** (or update to Apple's signed iOS 27.3.1, which
is also a stock iOS but not tested on this phone by this project). It is the
only configuration where boot, touch, charged battery, Wi-Fi, Bluetooth,
cellular, camera, Touch ID and the App Store are all known to work without a PC.

**No alternative operating system has a verified boot on a physical
iPhone SE 2020 (D79).** The only project that builds for D79 is Orchard Linux.
Its own device page says *"Should work, untested: everything it needs to install
is in place, and nobody has tried it on this model yet."* Only one A13 phone —
the iPhone 11 (N104) — has ever booted anything (RAM hardware-check,
2026-12-15), and that used `usbliter8` on an RP2350 board.

If an alternative OS is still wanted, the best candidate to test is
**Orchard Minimal Alpine** (not a full desktop). It is blocked today (see
below).

## Ranking

Scores are 0–5 evidence judgements, not hardware results. The total is weighted
(`launcher/options.py`): boot, touch and independent boot weigh most.

| # | Option | Status | Boot | Touch | Charging | Network | Apps | Perf | Indep. boot | Recovery | Score |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | iOS 26.5 (installed, unchanged) | VERIFIED | 5 | 5 | 5 | 5 | 5 | 4 | 5 | 5 | 4.92 |
| 2 | iOS 27.3.1 (latest signed update) | SUPPORTED BY VENDOR | 5 | 5 | 5 | 5 | 5 | 4 | 5 | 5 | 4.92 |
| 3 | iOS tethered jailbreak / downgrade | REQUIRES RP2350 HARDWARE | 1 | 2 | 3 | 3 | 1 | 4 | 0 | 3 | 1.93 |
| 4 | Orchard — Minimal Alpine | EXPERIMENTAL | 1 | 2 | 1 | 3 | 1 | 4 | 0 | 3 | 1.72 |
| 5 | Orchard — Omarchy A (desktop) | EXPERIMENTAL | 1 | 2 | 1 | 3 | 3 | 1 | 0 | 3 | 1.67 |
| 6 | Android (Project Sandcastle and ports) | UNAVAILABLE | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0.00 |
| 7 | Hoolock Linux (upstream) | UNAVAILABLE | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0.00 |
| 8 | Ubuntu Touch | UNAVAILABLE | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0.00 |
| 9 | postmarketOS / Nura | UNAVAILABLE | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0.00 |

Rows 6–9 have no D79 support and are shown for completeness. The exact order
of tied rows can vary; `se2020-linux options` prints the computed ranking.

## Option by option

### Stock iOS 26.5 (installed) — VERIFIED

- Boots without a PC, every feature works, recoverable through DFU restore (to
  the latest signed build, currently iOS 27.3.1, not back to 26.5).
- No jailbreak, no Linux. The phone stays an iPhone.
- Back up before any experiment. A restore loses 26.5.

### Stock iOS 27.3.1 — SUPPORTED BY VENDOR, not tested here

- Signed on 2026-12-21 (24C101). Apple lists iOS 27 for iPhone SE (2nd gen).
- Same strengths as above. No jailbreak covers iOS 27. Third-party trackers
  expect the SE 2 to lose the next major iOS release. Updating is one-way.
- Requires your approval; nothing in this repository starts an update.

### Orchard Minimal Alpine — EXPERIMENTAL, blocked

- Orchard's D79 page: *"Linux should install on the iPhone SE (2020) with
  Orchard, next to iOS."* Status: *"should install, untested"*.
- What the only real A13 test (iPhone 11 N104, 2026-12-15) showed: console on
  simpledrm, touch after manual `modprobe apple_hidspi_ts`, read-only NVMe,
  Wi-Fi scan, Bluetooth register, battery telemetry, USB network. Touch did not
  autoload; GPU, sound, microphones, camera, charging and charging control,
  rotation, Touch ID and cellular do not work on A13 yet.
- D79-specific data exists offline (patched iOS 18.6.2 iBSS, `t8030-d79` dtb,
  touch personality `C1F5D,5`, iOS 17.7 Wi-Fi firmware). None of it has run on
  this board.
- Boot route: `ibss` from `usbliter8` pwned DFU. On A13 that needs an RP2350
  board. Boot is tethered: every cold boot needs the PC and the board. The
  project's PC-only xHCI trigger is unverified.
- **Missing access route for iOS 26.5:** Orchard installs beside iOS by
  shrinking it, which needs an "access route" inside iOS. In `routes.toml` the
  only routes that fit `t8030` are `amethyst` (iOS 12.0–13.7) and `dopamine`
  (iOS 15.0–18.7.1 and 26.0–26.0.1). iOS 26.5 is in neither. So "make room"
  is expected to fail on this phone until Orchard adds a route or the phone is
  on a supported iOS version. This is derived from upstream files, not yet run
  on the phone.

### Orchard Omarchy A — EXPERIMENTAL, blocked

- Arch Linux ARM with the Omarchy touch desktop, installed by the Orchard app.
- Omarchy A's README lists confirmed installs only on A7–A12; A13 is not in the
  confirmed list.
- Same D79, tethered-boot and "make room" blockers as Minimal Alpine, plus a
  full desktop on a CPU-rendered screen with no GPU and no charging support.

### Tethered jailbreak / downgrade iOS — REQUIRES RP2350 HARDWARE

- Legacy-iOS-Kit supports D79 on iOS 13.4–16.6.1 only, tethered, with an RP2350
  board on every boot. `untethered-a12-a13-surrealra1n` is extremely
  experimental with no D79 test and still needs the board for the pwn step.
- `usbliter8-arctic` lists iPhone SE 2 (`d79ap`) but has verified kernel
  offsets only for iPhone 11 / 11 Pro; no verified SE 2 offsets.
- On D79, passcode/Touch ID triggers a SEP panic, the Home Button fails on
  iOS 13 and 15, and iOS 14–15 do not activate. App Store use is not reliable.
- No jailbreak covers iOS 26.5 or iOS 27.x in place.

### postmarketOS / Nura, Ubuntu Touch, Android, Hoolock Linux — UNAVAILABLE

- postmarketOS was renamed Nura (2026-09-27). It has only an experimental
  iPhone 11 (N104) page; no iPhone SE 2020 device port. That page needs an
  RP2350 and custom Hoolock forks, with touch, Wi-Fi, audio, camera and modem
  broken.
- Ubuntu Touch: UBports states it cannot be installed on an iPhone.
- Android: Project Sandcastle supports iPhone 7 / 7+ / iPod touch 7G only, last
  active 2020, uses checkm8 (A5–A11 only).
- Hoolock Linux upstream supports A7–A11 and T2 only. A13 exists only in
  experimental forks that Orchard and Nura use.

## Would a lightweight Linux beat a full desktop?

Yes, if Linux ever boots on D79. The GPU is missing on D79, so every desktop is
software-rendered on the phone CPU. A full desktop (Omarchy A, XFCE) spends RAM
and CPU on that rendering, and charging, sound, camera, rotation and Touch ID
are missing in any case. Minimal Alpine keeps the kernel, touch, Wi-Fi and
storage path without the desktop stack, so it is easier to test and more likely
to be usable. It does not remove the real blockers: D79 is untested, boot is
tethered and needs pwned DFU, and iOS 26.5 has no access route.

## What would change this ranking

1. A public D79 test report for Orchard (boot, touch, charging, Wi-Fi, sleep).
2. An Orchard access route that covers iOS 26.5 on `t8030`.
3. A verified PC-only A13 `usbliter8` transport (gate `pwned-dfu`).
4. Verified D79 offsets for a tethered or untethered iOS jailbreak.
5. Charging and GPU support for D79 in Orchard's kernel.

## What can be done without the phone

- Read-only host and phone diagnostics (`python3 launcher/diag.py`, on Wimblton).
- Backup (`idevicebackup2`) before anything else.
- Keep the phone on iOS and do not run any install until a candidate has
  evidence and the user approves.
