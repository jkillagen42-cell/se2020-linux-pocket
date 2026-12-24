# Capability split — physically verified versus experimental

Updated 2026-12-21. This page mirrors `launcher/capabilities.py`, which the
panel, the terminal launcher (`se2020-linux capabilities`) and the qualification
report use.

## Rule

A capability is **VERIFIED** only when a physical iPhone SE 2020 observation is
recorded. Host code, simulated sysfs, CI and compile checks are **HOST DEV
COMPLETE** at best. Everything else is **EXPERIMENTAL**, **AWAITING PHYSICAL
TEST**, **REQUIRES RP2350 HARDWARE** or **UNAVAILABLE**. No gate is weakened or
recorded by any tool in this repository.

## Physically verified (1 of 10)

| Capability | Status | Detail | Limit |
| --- | --- | --- | --- |
| Leave the installed iOS 26.5 untouched | VERIFIED | The phone boots, charges, uses Wi-Fi/Bluetooth/cellular, Touch ID and the App Store today. The 2026-12-19 host observation saw `iPhone12,8` in normal iOS mode on Wimblton. | iOS 26.5 is unsigned. A restore returns to current signed iOS (27.3.1), not 26.5. |

## Host development complete (no phone claim) (4)

| Capability | Status | Detail | Limit |
| --- | --- | --- | --- |
| Read-only USB, host and firmware diagnostics (`launcher/diag.py`) | HOST DEV COMPLETE | Reads sysfs, tools, xHCI controllers and whitelisted `ideviceinfo` fields. Never sends USB requests or writes to the phone. | All mode branches are checked with simulated sysfs. Live run on Wimblton still recommended. |
| One-click qualification and recovery report (`launcher/qualify.py`) | HOST DEV COMPLETE | Diagnostics, simulated-device self-tests, compile check, host doctor and status, saved redacted under `logs/`. | The live report has not been run on Wimblton in this cloud session. Never loads a module or resets USB. |
| Graphical project panel and DFU guide | HOST DEV COMPLETE | Local web pages with status, options, capabilities and recovery help. The panel has no destructive action. | The guide's live USB button steps are a phone test. |
| Isolated kernel module compile environment | HOST DEV COMPLETE | Rootless pinned Ubuntu 7.0.0-38 headers under `build/kernel-env/`, SHA-256 verified. Module compiles with W=1 and no warnings. | Compile and static audit only. Loading the module and the xHCI takeover remain physical tests. |

## Experimental (1)

| Capability | Status | Detail | Limit |
| --- | --- | --- | --- |
| PC-only xHCI short-Setup trigger (`pc-trigger/`) | EXPERIMENTAL | Ports the public usbliter8 T8030 sequence to the Linux PC xHCI controller. Payload headers match pinned upstream commit `479dbbf`; buffer bounds are tested; compiles cleanly. | No public PC-only A13 usbliter8 success exists. Standard PC USB host controllers cannot normally emit the sub-8-byte Setup packets the DWC2 bug needs. The lone Data Stage TRB is an approximation. Requires explicit approval to run. |

## Awaiting physical test (1)

| Capability | Status | Detail | Limit |
| --- | --- | --- | --- |
| Pwned DFU, RAM check, disk-file desktop and internal install | AWAITING PHYSICAL TEST | Gates `pwned-dfu`, `ram-touch`, `ram-wifi`, `ram-storage`, `disk-desktop`, `internal-install` stay locked until recorded in `state/results.json`. | No gate has passed. The internal install is destructive and refuses to run until all five prerequisites pass. |

## Requires RP2350 hardware (2)

| Capability | Status | Detail | Limit |
| --- | --- | --- | --- |
| Tethered iOS 13.4–16.6.1 downgrade / jailbreak (Legacy-iOS-Kit, surrealra1n) | REQUIRES RP2350 HARDWARE | Legacy-iOS-Kit supports D79 for iOS 13.4–16.6.1, tethered on every boot. | Needs an RP2350 board. Loses iOS 26.5, App Store activation on iOS 14–15, passcode/Touch ID and Home Button. Open upstream A12/A13 failure reports (surrealra1n issue #226). |
| Liter8 tethered custom iOS 27.2.1 on D79 | REQUIRES RP2350 HARDWARE | Upstream merged an experimental D79 port on 2026-12-21 with a reported hardware run using a Waveshare RP2350 USB-A. | Needs RP2350 hardware every boot. SEP, passcode, Touch ID and physical Home Button unavailable. Target 27.2.1 (24B156) is now unsigned for fresh restores. Not produced, installed or tested by this project. |

## Unavailable (1)

| Capability | Status | Detail | Limit |
| --- | --- | --- | --- |
| postmarketOS/Nura, Ubuntu Touch, Android, upstream Hoolock | UNAVAILABLE | None has an iPhone SE 2020 port. Nura has only an iPhone 11 testing page; Ubuntu Touch excludes iPhone; Project Sandcastle is iPhone 7/7+/iPod touch 7G; upstream Hoolock is A7–A11/T2. | No D79 installation or boot is possible with these projects today. |

## Why the new Liter8 result does not change the recommendation

Liter8's merged D79 port is a real upstream hardware result, but it is a
tethered **modified iOS**, not a free/independent OS: every boot needs an RP2350
board, SEP-dependent features are gone, the reported build is now unsigned, and
this project neither produces nor tests it. Stock iOS remains the only option
where every feature works and boot is independent.
