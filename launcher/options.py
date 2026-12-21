"""Operating-system options for the iPhone SE 2020 (D79, A13/T8030).

Checked on 2026-12-21 from the sources listed in docs/OS_OPTIONS.md and
docs/RESEARCH.md. Scores are evidence-based judgements, not hardware results:
5 is fully proven or very strong, 0 is absent or blocked. A candidate without a
verified physical D79 result cannot score high on independent boot.

Criteria, in the order requested:
  boot        boot reliability
  touch       touchscreen functionality
  charging    charging and battery
  network     networking (Wi-Fi, Bluetooth, USB network)
  apps        application support
  perf        performance (CPU rendering, RAM budget)
  standalone  independent boot without a PC
  recovery    recoverability and rollback
"""
from __future__ import annotations

from typing import Any

CRITERIA: tuple[tuple[str, str], ...] = (
    ("boot", "Boot reliability"),
    ("touch", "Touchscreen"),
    ("charging", "Charging / battery"),
    ("network", "Networking"),
    ("apps", "Applications"),
    ("perf", "Performance"),
    ("standalone", "Independent boot"),
    ("recovery", "Recoverability"),
)

# Labels (same vocabulary as launcher/research.py, plus vendor support).
VERIFIED = "VERIFIED"
SUPPORTED_BY_VENDOR = "SUPPORTED BY VENDOR"
EXPERIMENTAL = "EXPERIMENTAL"
AWAITING_PHONE = "AWAITING PHYSICAL TEST"
UNAVAILABLE = "UNAVAILABLE"
HARDWARE_REQUIRED = "REQUIRES RP2350 HARDWARE"

CANDIDATES: list[dict[str, Any]] = [
    {
        "id": "ios-current",
        "name": "iOS 26.5 (installed, leave unchanged)",
        "kind": "iOS",
        "status": VERIFIED,
        "scores": {"boot": 5, "touch": 5, "charging": 5, "network": 5, "apps": 5,
                   "perf": 4, "standalone": 5, "recovery": 5},
        "works": "Everything the phone does today: boot, touch, charged battery, Wi-Fi/Bluetooth/cellular, App Store, camera, Touch ID.",
        "limits": "iOS 26.5 is unsigned, so a restore returns to a newer iOS. No jailbreak or alternative OS on it.",
        "requires": "Nothing. No PC, no cable, no extra hardware.",
        "evidence": "This is the configuration the phone is running now. The 2026-12-19 host observation saw it in normal iOS mode on Wimblton.",
    },
    {
        "id": "ios-signed",
        "name": "iOS 27.3.1 (latest signed update)",
        "kind": "iOS",
        "status": SUPPORTED_BY_VENDOR,
        "scores": {"boot": 5, "touch": 5, "charging": 5, "network": 5, "apps": 5,
                   "perf": 4, "standalone": 5, "recovery": 5},
        "works": "Official Apple firmware for iPhone SE 2020. Signed on 2026-12-21 (24C101). Keeps every hardware feature.",
        "limits": "Not tested on this phone by this project. No jailbreak covers iOS 27. Moves away from 26.5 permanently. Third-party trackers expect SE 2 to lose the next major iOS.",
        "requires": "Wimbledon USB cable, backup, and explicit approval to update.",
        "evidence": "Apple support lists iOS 27 for iPhone SE (2nd generation); api.ipsw.me on 2026-12-21 shows 27.3.1 (24C101) and 27.3 (24C69) signed; 27.2.1 (24B156) and all 26.x unsigned.",
    },
    {
        "id": "ios-tethered-jailbreak",
        "name": "iOS with tethered jailbreak / downgrade (usbliter8)",
        "kind": "jailbroken iOS",
        "status": HARDWARE_REQUIRED,
        "scores": {"boot": 1, "touch": 2, "charging": 3, "network": 3, "apps": 1,
                   "perf": 4, "standalone": 0, "recovery": 3},
        "works": "A tethered iOS 13.4–16.6.1 downgrade or patched iOS via usbliter8-arctic. Amethyst jailbreak on iOS 12–13.",
        "limits": "Every cold boot needs the RP2350 board and a PC. On D79, passcode/Touch ID triggers a SEP panic and Home Button fails; iOS 14–15 do not activate (iOS 16 is documented to activate). usbliter8-arctic lists D79 but has no verified D79 kernel offsets. surrealra1n issue #226 reports open A12/A13 tether failures on 2026-12-21. No jailbreak covers iOS 26.5 or 27.x.",
        "requires": "RP2350 board (Pico 2 / Waveshare RP2350) plus Lightning-to-USB-A cable. Not PC-only.",
        "evidence": "Legacy-iOS-Kit wiki, surrealra1n known-issues wiki and issue #226, usbliter8-arctic README, Dopamine release notes (all checked 2026-12-21).",
    },
    {
        "id": "liter8-custom-ios",
        "name": "Liter8 tethered custom iOS 27.2.1 on D79",
        "kind": "modified iOS",
        "status": HARDWARE_REQUIRED,
        "scores": {"boot": 2, "touch": 2, "charging": 3, "network": 2, "apps": 1,
                   "perf": 4, "standalone": 0, "recovery": 2},
        "works": "Upstream merged an experimental D79 port on 2026-12-21 with a reported hardware run: erase restore, TSS ticket, SSH, normal boot to Setup and a repeat boot after power-off.",
        "limits": "Every boot needs an RP2350 board. SEP, passcode, Touch ID and the physical Home Button are unavailable (AssistiveTouch is enabled). Cellular and Apple services have limits. The reported build 27.2.1 (24B156) is now unsigned for fresh restores. Not produced or tested by this project.",
        "requires": "RP2350 board (Waveshare RP2350 USB-A in the report) plus Lightning cable. Not PC-only.",
        "evidence": "Xplo8E/Liter8 PR #46 (merged 2026-12-21T20:29Z) and docs/runs/IOS_27_2_24B156_D79AP_SE2020.md.",
    },
    {
        "id": "orchard-minimal-alpine",
        "name": "Orchard — Minimal Alpine (headless/touch base)",
        "kind": "Linux",
        "status": EXPERIMENTAL,
        "scores": {"boot": 1, "touch": 2, "charging": 1, "network": 3, "apps": 1,
                   "perf": 4, "standalone": 0, "recovery": 3},
        "works": "Orchard lists D79 as installable next to iOS. On the iPhone 11 (N104, 2026-12-15) RAM hardware-check worked over usbliter8: display console, touch after manual modprobe, NVMe read, Wi-Fi scan, Bluetooth, battery telemetry, USB network.",
        "limits": "Never booted on D79. Touch, Wi-Fi, storage, sleep are 'should work, untested'. GPU, sound, microphone, camera, charging, rotation, Touch ID, cellular are missing. Tethered: every cold boot needs pwned DFU from an RP2350 board. Orchard's access routes do not cover iOS 26.5, so 'make room' is expected to fail until a route is added (derived from routes.toml). Orchard's A13 bring-up page says only N104 booted, but the D431 page records live backlight/battery tests, so the bring-up text may be stale; D79 itself has no run.",
        "requires": "RP2350 board for pwned DFU, or an unproven PC-only trigger. Backup first.",
        "evidence": "orchardlinux.org/devices/iphone-se-2020/ ('should install, untested'), docs/devices/d79.md ('Tested by: Nobody yet'), docs/bring-up/a13.md (2026-12-15), docs/devices/d431.md, routes.toml (checked 2026-12-21).",
    },
    {
        "id": "orchard-omarchy-a",
        "name": "Orchard — Omarchy A (full touch desktop)",
        "kind": "Linux",
        "status": EXPERIMENTAL,
        "scores": {"boot": 1, "touch": 2, "charging": 1, "network": 3, "apps": 3,
                   "perf": 1, "standalone": 0, "recovery": 3},
        "works": "Arch Linux ARM desktop reworked for touch, installed by the Orchard installer. Desktop apps exist for arm64.",
        "limits": "A13 is not in Omarchy A's confirmed install list (confirmed only on A7–A12). On D79 every driver is untested and the GPU is missing, so the desktop is CPU-rendered with a heavy workload. Same tethered boot and 'make room' blocker as Minimal Alpine.",
        "requires": "RP2350 board for pwned DFU, or an unproven PC-only trigger. Backup first.",
        "evidence": "OrchardLinux/omarchy-a README (releases 0.6.2 / dev-20261218), orchardlinux.org D79 page ('Not yet: GPU, sound, microphone, camera, charging and rotation').",
    },
    {
        "id": "nura-postmarketos",
        "name": "postmarketOS / Nura",
        "kind": "Linux",
        "status": UNAVAILABLE,
        "scores": {"boot": 0, "touch": 0, "charging": 0, "network": 0, "apps": 0,
                   "perf": 0, "standalone": 0, "recovery": 0},
        "works": "Nothing on D79. Only iPhone 11 (N104) has an experimental testing page with USB networking and storage.",
        "limits": "No iPhone SE 2020 device port. No packaged A13 support; N104 page requires RP2350 and custom Hoolock forks.",
        "requires": "Not available.",
        "evidence": "Nura wiki (renamed from postmarketOS on 2026-09-27): only an Apple iPhone 11 testing page, not yet in the repositories; no D79 page.",
    },
    {
        "id": "ubuntu-touch",
        "name": "Ubuntu Touch (UBports)",
        "kind": "Linux",
        "status": UNAVAILABLE,
        "scores": {"boot": 0, "touch": 0, "charging": 0, "network": 0, "apps": 0,
                   "perf": 0, "standalone": 0, "recovery": 0},
        "works": "Nothing on iPhone.",
        "limits": "UBports states Ubuntu Touch cannot be installed on an iPhone.",
        "requires": "Not available.",
        "evidence": "ubports.com/switch-to-ubuntu-touch (page dated 2026-11-06).",
    },
    {
        "id": "android-sandcastle",
        "name": "Android (Project Sandcastle and ports)",
        "kind": "Android",
        "status": UNAVAILABLE,
        "scores": {"boot": 0, "touch": 0, "charging": 0, "network": 0, "apps": 0,
                   "perf": 0, "standalone": 0, "recovery": 0},
        "works": "Supported only on iPhone 7 / 7+ and iPod touch 7G.",
        "limits": "No A12/A13 support. Sandcastle is dormant since 2020 and uses checkm8, which covers A5–A11 only.",
        "requires": "Not available.",
        "evidence": "projectsandcastle.org/status, Sandcastle repository (last activity 2020).",
    },
    {
        "id": "hoolock-linux",
        "name": "Hoolock Linux (upstream)",
        "kind": "Linux",
        "status": UNAVAILABLE,
        "scores": {"boot": 0, "touch": 0, "charging": 0, "network": 0, "apps": 0,
                   "perf": 0, "standalone": 0, "recovery": 0},
        "works": "Upstream supports A7–A11 and T2 only. A13 lives only in experimental forks (yhavry, warp32767) that Orchard and Nura build on.",
        "limits": "No D79 support upstream.",
        "requires": "Not available upstream; use the Orchard route instead.",
        "evidence": "theapplewiki.com Hoolock Linux (2026-12-01), OrchardLinux/m1n1 notes.",
    },
]

# Score weights: independent boot and boot reliability matter most for a pocket
# computer that must work without a PC. Mean is weighted by these factors.
WEIGHTS: dict[str, float] = {
    "boot": 1.5,
    "touch": 1.5,
    "charging": 1.0,
    "network": 1.0,
    "apps": 1.0,
    "perf": 0.8,
    "standalone": 1.5,
    "recovery": 1.2,
}


def rank(candidates: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    """Return candidates sorted by weighted score, with score and max added."""
    items = list(CANDIDATES if candidates is None else candidates)
    total_weight = sum(WEIGHTS.values())
    ranked: list[dict[str, Any]] = []
    for item in items:
        scores = item.get("scores", {})
        weighted = sum(WEIGHTS[key] * float(scores.get(key, 0)) for key, _ in CRITERIA)
        ranked.append({**item, "score": round(weighted / total_weight, 2), "max_score": 5.0})
    ranked.sort(key=lambda entry: (-entry["score"], entry["name"]))
    for index, entry in enumerate(ranked, 1):
        entry["rank"] = index
    return ranked


def recommended() -> dict[str, Any]:
    return rank()[0]


def lightweight_analysis() -> dict[str, Any]:
    """Answer: would a lightweight Linux beat a full desktop on this device?"""
    return {
        "title": "Lightweight Linux versus a full desktop",
        "conclusion": (
            "On D79 the desktop choice cannot be tested yet because no Linux has booted on "
            "this board. If D79 brings up like the iPhone 11 test, a lightweight system is the "
            "better candidate: the GPU is missing, so every desktop is CPU-rendered, and a full "
            "desktop spends RAM and CPU on rendering. Minimal Alpine is the only lightweight "
            "target Orchard ships for D79. The reliable, fully working option remains stock iOS."
        ),
        "points": [
            "GPU desktop is listed as not working on D79; a full desktop (Omarchy A, XFCE) would be software-rendered on the phone CPU.",
            "Battery charging, sound, camera, rotation and Touch ID are missing on D79 in Orchard today, regardless of desktop choice.",
            "Minimal Alpine keeps the kernel, touch, Wi-Fi and storage path and skips the desktop stack, so it has the best chance of being usable and testable first.",
            "Neither Minimal Alpine nor a desktop changes the real blockers: D79 is untested, boot is tethered and needs pwned DFU, and Orchard's access routes do not cover iOS 26.5.",
        ],
    }


def summary_text() -> str:
    lines = ["Operating-system options for iPhone SE 2020 (D79/A13) — evidence ranking", ""]
    for item in rank():
        lines.append(f"{item['rank']}. {item['name']}  [{item['status']}]  score {item['score']}/5")
        lines.append(f"   works: {item['works']}")
        lines.append(f"   limits: {item['limits']}")
        lines.append(f"   needs: {item['requires']}")
    lines.append("")
    rec = recommended()
    lines.append(f"Most reliable candidate supported by evidence today: {rec['name']} ({rec['status']}).")
    lines.append("No alternative OS has a verified physical D79 boot result.")
    lines.append("Details and sources: docs/OS_OPTIONS.md and docs/RESEARCH.md")
    return "\n".join(lines)
