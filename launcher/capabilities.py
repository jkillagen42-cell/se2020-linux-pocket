"""Capability register: physically verified versus experimental.

This module is the single place that separates what is proven on the physical
iPhone SE 2020 from what is host-only, experimental, gated or blocked. It never
records a phone result: only state/results.json holds recorded observations.

Status labels are the ones required by AGENTS.md:
  VERIFIED                 proven by a recorded observation
  HOST DEV COMPLETE        implemented and checked on the host only
  EXPERIMENTAL             implemented, not proven on the hardware
  AWAITING PHYSICAL TEST   needs the physical phone
  UNAVAILABLE              blocked today by upstream or platform limits
  REQUIRES RP2350 HARDWARE the verified third-party route needs an RP2350 board
"""
from __future__ import annotations

from typing import Any

VERIFIED = "VERIFIED"
HOST_DEV_COMPLETE = "HOST DEV COMPLETE"
EXPERIMENTAL = "EXPERIMENTAL"
AWAITING_PHONE = "AWAITING PHYSICAL TEST"
UNAVAILABLE = "UNAVAILABLE"
HARDWARE_REQUIRED = "REQUIRES RP2350 HARDWARE"

PHYSICAL_VERIFICATION = "physically verified"
HOST_ONLY = "host only"
EXPERIMENTAL_SCOPE = "experimental"
PHONE_SCOPE = "phone test required"
BLOCKED_SCOPE = "blocked"

CAPABILITIES: list[dict[str, Any]] = [
    {
        "id": "leave-ios-untouched",
        "name": "Leave the installed iOS 26.5 untouched",
        "status": VERIFIED,
        "scope": PHYSICAL_VERIFICATION,
        "detail": "The phone boots, charges, uses Wi-Fi/Bluetooth/cellular, Touch ID and the App Store today. The 2026-12-19 host observation saw iPhone12,8 in normal iOS mode on Wimblton.",
        "limits": "iOS 26.5 is unsigned. A restore returns to current signed iOS (27.3.1), not 26.5.",
    },
    {
        "id": "read-only-diagnostics",
        "name": "Read-only USB, host and firmware diagnostics",
        "status": HOST_DEV_COMPLETE,
        "scope": HOST_ONLY,
        "detail": "launcher/diag.py reads sysfs, tools, xHCI controllers and whitelisted ideviceinfo fields. It never sends USB requests or writes to the phone.",
        "limits": "Checked against real sysfs only on 2026-12-19 for the iOS-mode connection; all mode branches are checked with simulated sysfs trees.",
    },
    {
        "id": "qualification-utility",
        "name": "One-click Wimblton qualification and recovery report",
        "status": HOST_DEV_COMPLETE,
        "scope": HOST_ONLY,
        "detail": "launcher/qualify.py and scripts/qualify-wimbledon.sh run diagnostics, self-tests, a compile check, host doctor and status, then write a redacted report with recovery steps.",
        "limits": "The live report has not been run on Wimblton in this cloud session. It never loads a module or resets USB.",
    },
    {
        "id": "graphical-panel-guide",
        "name": "Graphical project panel and DFU guide",
        "status": HOST_DEV_COMPLETE,
        "scope": HOST_ONLY,
        "detail": "launcher/panel.py and scripts/dfu-guide.py are local web pages. They show status, options, capabilities and recovery help. The panel has no destructive action.",
        "limits": "The guide's live USB button steps are a phone test; no USB interaction has been run here.",
    },
    {
        "id": "isolated-module-build",
        "name": "Isolated kernel module compile environment",
        "status": HOST_DEV_COMPLETE,
        "scope": HOST_ONLY,
        "detail": "scripts/kernel-build-env.sh downloads pinned Ubuntu 7.0.0-38 headers, verifies checksums and builds pc-trigger/se2020_xhci.ko with W=1 and no root.",
        "limits": "Compile and static audit only. Loading the module, taking over xHCI and sending the T8030 sequence remain physical tests.",
    },
    {
        "id": "pc-only-xhci-trigger",
        "name": "PC-only xHCI short-Setup trigger",
        "status": EXPERIMENTAL,
        "scope": EXPERIMENTAL_SCOPE,
        "detail": "pc-trigger/ ports the public usbliter8 T8030 sequence to the Linux PC xHCI controller. The payload headers match pinned upstream commit 479dbbf and compile cleanly.",
        "limits": "No public PC-only A13 usbliter8 success exists. A PC USB host controller cannot normally emit the sub-8-byte Setup packets the DWC2 bug needs. The lone Data Stage TRB is an approximation. Requires explicit approval to run.",
    },
    {
        "id": "phone-boot-gates",
        "name": "Pwned DFU, RAM check, disk-file desktop and internal install",
        "status": AWAITING_PHONE,
        "scope": PHONE_SCOPE,
        "detail": "Gates pwned-dfu, ram-touch, ram-wifi, ram-storage, disk-desktop and internal-install are defined in launcher/gates.py and stay locked until recorded.",
        "limits": "No gate has passed. The internal install is destructive and refuses to run until all five prerequisites are recorded as pass.",
    },
    {
        "id": "tethered-ios-downgrade",
        "name": "Tethered iOS 13.4-16.6.1 downgrade / jailbreak (Legacy-iOS-Kit, surrealra1n)",
        "status": HARDWARE_REQUIRED,
        "scope": BLOCKED_SCOPE,
        "detail": "Legacy-iOS-Kit supports D79 for iOS 13.4-16.6.1, tethered on every boot.",
        "limits": "Needs an RP2350 board. Loses iOS 26.5, App Store activation (iOS 14-15), passcode/Touch ID and the Home Button. Upstream surrealra1n has open A12/A13 failure reports.",
    },
    {
        "id": "liter8-custom-ios",
        "name": "Liter8 tethered custom iOS 27.2.1 on D79",
        "status": HARDWARE_REQUIRED,
        "scope": BLOCKED_SCOPE,
        "detail": "Upstream Liter8 merged an experimental D79 port on 2026-12-21 with a reported hardware run (erase restore, boot, repeat boot) using a Waveshare RP2350 USB-A.",
        "limits": "Needs RP2350 hardware on every boot. SEP, passcode, Touch ID and the physical Home button are unavailable. The target build 27.2.1 (24B156) is now unsigned for fresh restores. Not produced, installed or tested by this project.",
    },
    {
        "id": "other-os",
        "name": "postmarketOS/Nura, Ubuntu Touch, Android, upstream Hoolock",
        "status": UNAVAILABLE,
        "scope": BLOCKED_SCOPE,
        "detail": "None has an iPhone SE 2020 port. Nura has only an iPhone 11 testing page; Ubuntu Touch excludes iPhone; Project Sandcastle is iPhone 7/7+/iPod touch 7G; upstream Hoolock is A7-A11/T2.",
        "limits": "No D79 installation or boot is possible with these projects today.",
    },
]


def by_status(status: str) -> list[dict[str, Any]]:
    return [item for item in CAPABILITIES if item.get("status") == status]


def verified() -> list[dict[str, Any]]:
    """Only physically verified capabilities (today: leave iOS untouched)."""
    return by_status(VERIFIED)


def experimental() -> list[dict[str, Any]]:
    """Implemented or proposed capabilities that are not physically verified."""
    return [item for item in CAPABILITIES if item.get("status") != VERIFIED]


def grouped() -> dict[str, list[dict[str, Any]]]:
    return {
        "verified": verified(),
        "experimental": [item for item in CAPABILITIES if item.get("status") == EXPERIMENTAL],
        "host_dev": by_status(HOST_DEV_COMPLETE),
        "awaiting_phone": by_status(AWAITING_PHONE),
        "hardware_required": by_status(HARDWARE_REQUIRED),
        "unavailable": by_status(UNAVAILABLE),
    }


def summary_text() -> str:
    lines = ["Capability split: physically verified versus experimental", ""]
    groups = grouped()
    headings = [
        ("verified", "Physically verified"),
        ("experimental", "Experimental (not proven on hardware)"),
        ("host_dev", "Host development complete (no phone claim)"),
        ("awaiting_phone", "Awaiting physical test"),
        ("hardware_required", "Requires RP2350 hardware"),
        ("unavailable", "Unavailable"),
    ]
    for key, title in headings:
        items = groups[key]
        lines.append(f"{title}:")
        if not items:
            lines.append("  (none)")
        for item in items:
            lines.append(f"  - {item['name']} [{item['status']}]")
            lines.append(f"    {item['detail']}")
            lines.append(f"    limit: {item['limits']}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"
