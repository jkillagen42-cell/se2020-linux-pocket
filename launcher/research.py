"""Researched status of both development paths.

Every entry records where the fact comes from and when it was checked. The
launcher and panel render this data; it is not a hardware result. Facts marked
unverified do not become verified until a recorded observation exists.
"""
from __future__ import annotations

RESEARCH_DATE = "2026-12-21 (live upstream re-check)"

# Labels used across the launcher, panel and docs.
VERIFIED = "VERIFIED"
HOST_DEV_COMPLETE = "HOST DEV COMPLETE"
EXPERIMENTAL = "EXPERIMENTAL"
AWAITING_PHONE = "AWAITING PHYSICAL TEST"
UNAVAILABLE = "UNAVAILABLE"
HARDWARE_REQUIRED = "REQUIRES RP2350 HARDWARE"

PATH_A = {
    "id": "path-a",
    "title": "Path A — Native Linux pocket computer",
    "status": EXPERIMENTAL,
    "summary": (
        "Orchard lists the iPhone SE 2020 (D79) as installable, but its D79 page "
        "says 'Tested by: Nobody yet' and its device.toml says nothing has run on "
        "this board. The A13 bring-up page (state 2026-12-15) says only the "
        "iPhone 11 (N104) booted, though Orchard's D431 page records live "
        "backlight and battery tests, so that page may be stale. D79 has never "
        "booted Linux. Every A13 entry is usbliter8, which needs an RP2350 board. "
        "This repository keeps a PC-only xHCI trigger as an untested experiment."
    ),
    "items": [
        {"name": "Zorin 18.2 host setup and doctor", "status": HOST_DEV_COMPLETE,
         "detail": "host/setup-wimbledon.sh and host/doctor.sh; no phone writes."},
        {"name": "Launcher, gates and state file", "status": HOST_DEV_COMPLETE,
         "detail": "Unit-tested. The install gate stays locked until the phone gates pass."},
        {"name": "XFCE + Onboard rootfs configuration", "status": HOST_DEV_COMPLETE,
         "detail": "Staged files only; not yet tested on the phone."},
        {"name": "Read-only diagnostics, self-tests and qualification", "status": HOST_DEV_COMPLETE,
         "detail": "Simulated-device self-test 20/20 passes. One-click qualification writes a redacted report. Never loads a module or sends USB requests."},
        {"name": "Isolated kernel module compile environment", "status": HOST_DEV_COMPLETE,
         "detail": "Pinned Ubuntu 7.0.0-38 headers are downloaded rootless into build/kernel-env and verified by SHA-256. The module compiles with W=1 and no warnings; it is not loaded."},
        {"name": "PC-only xHCI trigger module", "status": EXPERIMENTAL,
         "detail": "Compiles cleanly against 7.0.0-38 headers. Payload headers match pinned upstream 479dbbf; buffer bounds are tested. No public PC-only A13 usbliter8 success exists. The lone Data Stage TRB is an approximation. Requires explicit approval to run."},
        {"name": "Pwned DFU on the phone", "status": AWAITING_PHONE,
         "detail": "Gate 1. Must show CPID:8030 and PWND:[usbliter8] in the DFU serial."},
        {"name": "RAM hardware-check", "status": AWAITING_PHONE,
         "detail": "Gates ram-touch, ram-wifi, ram-storage."},
        {"name": "Disk-file XFCE desktop", "status": AWAITING_PHONE,
         "detail": "Gate disk-desktop. Does not erase internal storage."},
        {"name": "Internal install", "status": AWAITING_PHONE,
         "detail": "Destructive. Gated by gates.py; erases iOS 26.5."},
    ],
    "sources": [
        ("Orchard D79 device page", "https://github.com/OrchardLinux/orchard/blob/main/docs/devices/d79.md"),
        ("Orchard A13 bring-up notes", "https://github.com/OrchardLinux/orchard/blob/main/docs/bring-up/a13.md"),
        ("Orchard D431 device page (live backlight/battery tests)", "https://raw.githubusercontent.com/OrchardLinux/orchard/main/docs/devices/d431.md"),
        ("Orchard compatibility table", "https://github.com/OrchardLinux/orchard/blob/main/docs/compatibility.md"),
        ("Project Cascadia A13 track", "https://github.com/rzxvx/Project-Cascadia/tree/091d441/devices/a13"),
        ("Orchard tools v0.4.45", "https://github.com/OrchardLinux/tools/releases/tag/v0.4.45"),
    ],
}

PATH_B = {
    "id": "path-b",
    "title": "Path B — Retain iOS, downgrade and jailbreak",
    "status": UNAVAILABLE,
    "summary": (
        "The installed iOS 26.5 (23F77) is unsigned and not supported by any "
        "current jailbreak for A13. The only downgrade route is a tethered "
        "usbliter8 restore to iOS 13.4–16.6.1, and Liter8 has an experimental "
        "tethered custom iOS 27.2.1 port for D79. Both need an RP2350 board on "
        "every boot and do not keep iOS 26.5 features. App Store, Touch ID, "
        "passcode, activation and Home Button each have known blockers."
    ),
    "items": [
        {"name": "Jailbreak on installed iOS 26.5", "status": UNAVAILABLE,
         "detail": "Dopamine 3.0.13 supports A13 on iOS 17.4–18.7.1 and 26.0–26.0.1; 3.0.5 added 26.1 beta 1–3. iOS 26.5 is not supported."},
        {"name": "TrollStore", "status": UNAVAILABLE,
         "detail": "Capped at iOS 17.0 by the CoreTrust fix in 17.0.1. No iOS 18 or 26 support."},
        {"name": "Taurine", "status": UNAVAILABLE,
         "detail": "iOS 14.0–14.8.1 only."},
        {"name": "Amethyst", "status": HARDWARE_REQUIRED,
         "detail": "Jailbreak for iOS 12.0–13.7 (MIT). Useful only after a tethered downgrade to iOS 12/13."},
        {"name": "Tethered downgrade via Legacy-iOS-Kit", "status": HARDWARE_REQUIRED,
         "detail": "iPhone SE 2020 is listed for iOS 13.4–16.6.1. Needs an RP2350 board to pwn and to boot after every reboot. Not a return to iOS 26.5. Upstream surrealra1n has open A12/A13 failure reports (issue #226, 2026-12-21)."},
        {"name": "Liter8 tethered custom iOS 27.2.1 on D79", "status": HARDWARE_REQUIRED,
         "detail": "Upstream PR #46 merged 2026-12-21 with a reported D79 hardware run (erase restore, boot, repeat boot) using a Waveshare RP2350 USB-A. Experimental; SEP, passcode, Touch ID and physical Home Button unavailable; target 24B156 is now unsigned. Not produced or tested by this project."},
        {"name": "Untethered downgrade (untethered-a12-a13-surrealra1n)", "status": EXPERIMENTAL,
         "detail": "Extremely experimental. iOS 13.4–15.x. The only tested untether is iOS 15.2.1 on iPhone 11 Pro Max. No D79 test. The pwn step still needs the RP2350 board."},
        {"name": "doublera1n secondary jailbroken volume", "status": HARDWARE_REQUIRED,
         "detail": "Listed targets include iPhone SE 2 (d79ap), needs an RP2350 board. README says only iPhone 11 Pro on iOS 27.2 has booted so far; no D79 boot evidence."},
        {"name": "SEP-dependent features after downgrade", "status": UNAVAILABLE,
         "detail": "On current-SEP devices, passcode/Touch ID triggers a SEP panic; iOS 14–15 do not activate; Home Button fails on iOS 13 and 15. App Store use is not reliable on these builds."},
        {"name": "Keep iOS 26.5 with no changes (baseline)", "status": VERIFIED,
         "detail": "Doing nothing keeps iOS, App Store and all hardware features. It is the only fully working configuration today."},
        {"name": "Signed restore to latest iOS", "status": AWAITING_PHONE,
         "detail": "iPhone12,8 currently signs iOS 27.3.1 (24C101) and 27.3 (24C69). iOS 27.2.1 (24B156) and all 26.x builds are unsigned. A restore returns to current iOS, not 26.5."},
    ],
    "sources": [
        ("Legacy-iOS-Kit repository", "https://github.com/LukeZGD/Legacy-iOS-Kit"),
        ("Legacy-iOS-Kit A12/A13 tethered wiki", "https://github.com/LukeZGD/Legacy-iOS-Kit/wiki/A12-A13-Tethered"),
        ("Legacy-iOS-Kit usbliter8 wiki", "https://github.com/LukeZGD/Legacy-iOS-Kit/wiki/usbliter8"),
        ("untethered-a12-a13-surrealra1n", "https://github.com/tnix100/untethered-a12-a13-surrealra1n"),
        ("surrealra1n known issues", "https://github.com/pwnerblu/surrealra1n/wiki/Known-Issues-with-%2Asome%2A-tethered-downgrades"),
        ("ios.cfw.guide Dopamine", "https://ios.cfw.guide/installing-dopamine"),
        ("ios.cfw.guide FAQ", "https://ios.cfw.guide/faq"),
        ("Dopamine releases", "https://github.com/opa334/Dopamine/releases"),
        ("TrollStore releases", "https://github.com/opa334/TrollStore/releases"),
        ("Taurine releases", "https://github.com/Odyssey-Team/Taurine/releases"),
        ("Amethyst repository", "https://github.com/staturnzz/amethyst"),
        ("Liter8 D79 PR #46 (merged 2026-12-21)", "https://github.com/Xplo8E/Liter8/pull/46"),
        ("Liter8 D79 device run record", "https://github.com/Xplo8E/Liter8/blob/main/docs/runs/IOS_27_2_24B156_D79AP_SE2020.md"),
        ("doublera1n", "https://github.com/34306/doublera1n"),
        ("surrealra1n issue #226", "https://github.com/pwnerblu/surrealra1n/issues/226"),
        ("iphone12,8 signing status", "https://ipsw.me/iPhone12,8"),
    ],
}

PC_ONLY_FEASIBILITY = {
    "title": "PC-only exploit feasibility",
    "status": EXPERIMENTAL,
    "facts": [
        "usbliter8 abuses the Synopsys DWC2 USB controller: its 3-slot Setup packet ring rewinds the DMA write pointer on the 4th packet, and undersized sub-8-byte Setup packets step it backwards. Standard PC USB host controllers enforce spec-compliant packets.",
        "The public usbliter8 README says the default Mac/PC USB stack cannot reach the bug, so an RP2350 board generates the raw signalling on D+/D- with PIO. RP2040 does not work for A13.",
        "No public, independently verified PC-only or xHCI-only A13 usbliter8 success was found as of 2026-12-21. Elcomsoft's comparison lists usbliter8 as runs on a PC: NO; runs with a USB controller: NO; custom USB implementation: YES.",
        "The only named board-free research direction is a speculative host-reachable DFU bug (length/state confusion in the DFU protocol layer); nothing has been found.",
        "This repository's pc-trigger/ module is the project's own xHCI transport. It is not based on a proven xHCI implementation of usbliter8.",
        "The payload headers match the pinned public usbliter8 T8030 source commit 479dbbf (handler and shellcode SHA-256 checked). The xHCI transport itself is unverified; the module compiles cleanly against 7.0.0-38 headers and is never auto-loaded.",
        "checkm8 does not work on A12/A13; checkra1n and palera1n exclude those chips.",
        "Risks of the experimental step: the trigger unbinds xhci_hcd for the selected controller, so other USB devices on that controller disconnect briefly; a failed attempt can leave the phone in DFU until it is rebooted; a controller error can make the module and driver need a manual rebind.",
    ],
}

BACKUP_RECOVERY = {
    "status": AWAITING_PHONE,
    "items": [
        "Back up iOS data and check the backup with libimobiledevice before any experimental step.",
        "A failed trigger writes no storage; rebooting the phone returns it to iOS.",
        "The latest signed iPhone12,8 IPSW (iOS 27.3.1 24C101 or 27.3 24C69 on 2026-12-21) restores through idevicerestore; this returns to current iOS, not 26.5.",
        "Save SHSH blobs if possible, but blob restores are not viable on A12+ because SEP and baseband must be signed at restore time.",
    ],
}


def source_lines() -> list[str]:
    lines = []
    for group in (PATH_A, PATH_B):
        lines.append(group["title"])
        for name, url in group["sources"]:
            lines.append(f"- {name}: {url}")
    return lines
