"""Gate rules for the iPhone SE 2020 pocket computer.

Host-only development is not represented here. Every gate in this module needs the
physical iPhone SE 2020 and, for the boot gates, Wimbledon attached by USB.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, Mapping, Optional


@dataclass(frozen=True)
class Gate:
    name: str
    title: str
    requires: tuple[str, ...]
    phone_test: str
    destructive: bool = False
    post_install: bool = False


GATES: Dict[str, Gate] = {
    "pwned-dfu": Gate(
        "pwned-dfu",
        "PC-only pwned DFU",
        (),
        "The DFU serial or lsusb shows CPID:8030 and PWND:[usbliter8].",
    ),
    "ram-touch": Gate(
        "ram-touch",
        "Touch input in RAM",
        ("pwned-dfu",),
        "Touch events appear on /dev/input/event* and land correctly.",
    ),
    "ram-wifi": Gate(
        "ram-wifi",
        "Wi-Fi in RAM",
        ("pwned-dfu",),
        "wlan0 scans, associates and gets a DHCP address.",
    ),
    "ram-storage": Gate(
        "ram-storage",
        "NVMe read in RAM",
        ("pwned-dfu",),
        "Orchard hardware-check storage completes its read-only NVMe test.",
    ),
    "disk-desktop": Gate(
        "disk-desktop",
        "XFCE + Onboard from a PC disk file",
        ("pwned-dfu", "ram-touch", "ram-wifi", "ram-storage"),
        "The XFCE desktop, Onboard, touch, file manager and Wi-Fi work without erasing internal storage.",
    ),
    "internal-install": Gate(
        "internal-install",
        "Minimal Alpine on internal storage",
        ("pwned-dfu", "ram-touch", "ram-wifi", "ram-storage", "disk-desktop"),
        "iOS is erased and Linux boots from the internal NVMe with XFCE and Onboard.",
        destructive=True,
    ),
    "cold-boot": Gate(
        "cold-boot",
        "Repeat cold boot",
        ("internal-install",),
        "After a power cycle, the PC trigger and orchard launch start the installed Linux again.",
        post_install=True,
    ),
    "persistence": Gate(
        "persistence",
        "File persistence",
        ("internal-install",),
        "A test file written in Linux survives a reboot into Linux.",
        post_install=True,
    ),
    "suspend": Gate(
        "suspend",
        "Suspend and resume",
        ("internal-install",),
        "Sleep and wake work; if they do not, use cold boot and report the limit.",
        post_install=True,
    ),
    "charging": Gate(
        "charging",
        "Battery and charging",
        ("internal-install",),
        "Report the observed D79 charging behavior; Orchard lists charging as missing.",
        post_install=True,
    ),
    "recovery-ios": Gate(
        "recovery-ios",
        "Recovery to iOS",
        ("internal-install",),
        "The documented latest-signed IPSW recovery path completes.",
        post_install=True,
    ),
}

# The first five gates are the only ones that unlock the destructive install.
INSTALL_GATES: tuple[str, ...] = (
    "pwned-dfu",
    "ram-touch",
    "ram-wifi",
    "ram-storage",
    "disk-desktop",
)

PHONE_GATE_ORDER: tuple[str, ...] = tuple(GATES.keys())
POST_INSTALL_GATES: tuple[str, ...] = tuple(
    name for name, gate in GATES.items() if gate.post_install
)


class GateError(ValueError):
    """A gate name or recorded result is invalid."""


def _results_view(results: Mapping[str, object]) -> Mapping[str, object]:
    return results if isinstance(results, Mapping) else {}


def result_status(results: Mapping[str, object], gate: str) -> str:
    """Return pass, fail, or missing for one gate."""
    if gate not in GATES:
        raise GateError(f"unknown gate: {gate}")
    raw = _results_view(results).get(gate, {})
    if isinstance(raw, Mapping):
        value = raw.get("status", "missing")
    elif isinstance(raw, str):
        value = raw
    else:
        value = "missing"
    return value if value in {"pass", "fail", "missing"} else "missing"


def passed(results: Mapping[str, object], gate: str) -> bool:
    return result_status(results, gate) == "pass"


def missing_prerequisites(results: Mapping[str, object], gate: str) -> tuple[str, ...]:
    """Prerequisites that have not passed. A failed prerequisite is included."""
    if gate not in GATES:
        raise GateError(f"unknown gate: {gate}")
    return tuple(
        dep for dep in GATES[gate].requires if not passed(results, dep)
    )


def can_record(
    results: Mapping[str, object], gate: str, status: str
) -> tuple[bool, str]:
    """Say whether a pass/fail can be recorded now.

    A failure is always recordable. A pass requires every prerequisite to have
    passed already, so a phone-side item cannot silently jump its gate.
    """
    if gate not in GATES:
        return False, f"unknown gate: {gate}"
    if status not in {"pass", "fail"}:
        return False, "status must be pass or fail"
    if status == "pass":
        missing = missing_prerequisites(results, gate)
        if missing:
            return False, "prerequisites not passed: " + ", ".join(missing)
    return True, "ok"


def install_blockers(results: Mapping[str, object]) -> tuple[str, ...]:
    """Return the install gates that are not recorded as pass."""
    return tuple(gate for gate in INSTALL_GATES if not passed(results, gate))


def install_ready(results: Mapping[str, object]) -> bool:
    return not install_blockers(results)


def install_gate_reason(results: Mapping[str, object]) -> str:
    blockers = install_blockers(results)
    if not blockers:
        return "all install gates are recorded as passed"
    return "install is gated until these pass: " + ", ".join(blockers)


def next_gate(results: Mapping[str, object]) -> Optional[str]:
    """The first phone gate that can be attempted next, if any."""
    for name in PHONE_GATE_ORDER:
        if passed(results, name):
            continue
        if not missing_prerequisites(results, name):
            return name
    return None


def gate_label(results: Mapping[str, object], gate: str) -> str:
    """A short label for the status table."""
    if gate not in GATES:
        raise GateError(f"unknown gate: {gate}")
    state = result_status(results, gate)
    if state == "pass":
        return "PASS"
    if state == "fail":
        return "FAIL — PHONE TEST REQUIRED"
    if missing_prerequisites(results, gate):
        return "GATED — PHONE TEST REQUIRED"
    return "PHONE TEST REQUIRED"


def status_rows(results: Mapping[str, object]) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for name in PHONE_GATE_ORDER:
        gate = GATES[name]
        rows.append(
            {
                "name": name,
                "title": gate.title,
                "status": result_status(results, name),
                "label": gate_label(results, name),
                "requires": list(gate.requires),
                "destructive": gate.destructive,
                "post_install": gate.post_install,
                "phone_test": gate.phone_test,
            }
        )
    return rows


def validate_recorded_gates(results: Mapping[str, object]) -> list[str]:
    """Return consistency warnings without deleting a user's recorded result."""
    warnings: list[str] = []
    for name in PHONE_GATE_ORDER:
        if not passed(results, name):
            continue
        for dep in GATES[name].requires:
            if not passed(results, dep):
                warnings.append(f"{name} is marked pass but {dep} is not pass")
    return warnings


def empty_results() -> Dict[str, object]:
    return {}
