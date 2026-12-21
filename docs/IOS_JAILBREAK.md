# Path B — retain iOS: downgrade and jailbreak research

Status on 2026-12-21: **UNAVAILABLE for the installed iOS 26.5.** The only
downgrade route needs an RP2350 board and gives up iOS 26.5 and several
hardware features. Facts come from `docs/RESEARCH.md`.

## The installed configuration

- iPhone SE 2020, `iPhone12,8`, D79, A13/T8030.
- Installed iOS 26.5 (23F77). Apple no longer signs it.
- Currently signed for `iPhone12,8`: iOS 27.3 (24C69) and iOS 27.2.1 (24B156).

## Options and why each is blocked

| Option | Result today | Why |
| --- | --- | --- |
| Leave iOS 26.5 untouched | **Verified working** | Keeps App Store, Touch ID, passcode, camera, charging, activation and every hardware feature. This is the baseline. |
| Jailbreak iOS 26.5 in place | **Unavailable** | Dopamine (latest 3.0.13) supports A13 on iOS 17.4–18.7.1 and 26.0–26.0.1, plus 26.1 betas. No jailbreak covers 26.5. |
| TrollStore | **Unavailable** | Capped at iOS 17.0 by the CoreTrust fix in 17.0.1. |
| Taurine | **Unavailable** | iOS 14.0–14.8.1 only. |
| Update to current iOS and jailbreak | **Unavailable** | The signed versions are 27.2.1 and 27.3; no jailbreak covers them. |
| Blob-based downgrade (futurerestore) | **Unavailable** | On A12 and newer, SEP and baseband must be signed at restore time. Saved blobs alone cannot restore 26.5. |
| Tethered downgrade with Legacy-iOS-Kit | **Needs RP2350 hardware** | Supports iPhone SE 2020 on iOS 13.4–16.6.1. Needs a `usbliter8`-compatible board to pwn and to boot after every reboot. Not iOS 26.5. |
| Untethered downgrade with untethered-a12-a13-surrealra1n | **Extremely experimental** | iOS 13.4–15.x. Only tested on iPhone 11 Pro Max, iOS 15.2.1. No D79 proof. The pwn step still needs the RP2350 board. |
| Amethyst jailbreak after a downgrade | **Needs RP2350 hardware first** | Works on iOS 12.0–13.7. Only useful after the tether downgrade. |

## Feature cost of the tethered downgrade

- **App Store:** activation is the blocker. With a current SEP, iOS 14–15 do not
  activate, and iOS 16.x on D79 has no reported working activation. Without
  activation, App Store use is not reliable.
- **Touch ID and passcode:** on current-SEP devices, setting a passcode or Touch
  ID causes a SEP panic. The public wiki says this will not be fixed.
- **Home Button:** does not work on iOS 13 and 15 on D79.
- **Tethered boot:** every reboot needs the RP2350 board and a PC.
- **No iOS 26.5:** a restore returns to iOS 27.x, not 26.5.

So Path B cannot meet “retain App Store functionality and as many original
hardware features as possible” on this phone with the current tools. The honest
best option for retaining iOS is to leave iOS 26.5 in place.

## What the project provides for Path B

- Detection of the phone's current mode (`launcher/diag.py`, panel, DFU guide).
- Backup and recovery guidance (`docs/RECOVERY.md`) using libimobiledevice and
  `idevicerestore`.
- The research record (`docs/RESEARCH.md`) with source URLs.
- No downgrade or jailbreak automation. None of those tools is installed or
  driven by this repository, because the path is blocked and hardware-gated.

## Ownership and safety rules

- Do not bypass Activation Lock, iCloud lock or ownership protections.
- Do not restore, update, downgrade or jailbreak the phone without explicit
  approval.
- Record what is observed, not what a guide claims.

## Sources

See `docs/RESEARCH.md`.
