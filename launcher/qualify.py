#!/usr/bin/env python3
"""One-click Wimblton qualification and recovery report (read-only).

Runs the read-only device/host diagnostics, simulated-device self-tests, a
compile check (never a module load), the host doctor, the gate status and the
OS/capability summaries. Writes a redacted text and JSON report under logs/
with complete recovery instructions. Never sends USB requests, never loads a
module, never resets USB and never writes to the phone.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
from typing import Any

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import capabilities  # noqa: E402
import diag  # noqa: E402
import options  # noqa: E402
from gates import GATES, install_blockers, install_gate_reason, next_gate, status_rows  # noqa: E402
from state import StateError, load  # noqa: E402

RECOVERY_STEPS: list[dict[str, Any]] = [
    {
        "title": "Before any experimental step",
        "steps": [
            "Run `se2020-linux qualify` (or `make qualify`) and keep the redacted report. It never modifies the phone.",
            "Back up the phone with libimobiledevice: `idevicebackup2 backup --full <private-folder>`. Check that the backup finishes and keep it private.",
            "Check that `scripts/recover-ios.sh` can find the latest signed iPhone12,8 IPSW. It verifies SHA-256 before it touches the phone.",
            "Keep the serial number and ECID out of public logs. The diagnostics and qualification reports redact them.",
            "Do not run any destructive step while a gate is failed or not recorded.",
        ],
    },
    {
        "title": "Enter DFU without erasing anything",
        "steps": [
            "Run `se2020-linux guide` (or `scripts/guide-dfu.sh`). It opens a local page with a Start button, countdown and live USB detection. It never restores, updates or erases.",
            "From iOS: press Volume Up once, press Volume Down once, then press and hold Side until the screen goes black. Keep holding Side, also press and hold Volume Down for 5 seconds, then release Side and keep holding Volume Down. The screen stays black and the phone shows 05ac:1227.",
            "From Recovery Mode: hold Side and Volume Down together for 4 seconds, release Side, and keep holding Volume Down for up to 12 seconds.",
            "Confirm with `python3 launcher/diag.py --device-only` or `python3 launcher/diag.py --watch --wait-dfu`.",
        ],
    },
    {
        "title": "If the PC-only trigger fails or does not pwn",
        "steps": [
            "A failed trigger writes no storage. Reboot the phone to return to iOS.",
            "If the phone stays in DFU, unplug it, replug it and use the DFU guide again. DFU alone erases nothing.",
            "If the xHCI controller did not rebind, run `sudo modprobe xhci_pci` or reboot the PC.",
            "Record `se2020-linux record pwned-dfu fail \"what you saw\"` and stop. Do not erase iOS to fix a failed trigger.",
            "Collect `python3 launcher/diag.py --save-log` and read `docs/RECOVERY.md`.",
        ],
    },
    {
        "title": "Roll back from the disk-file desktop test",
        "steps": [
            "A disk-file install does not erase internal storage.",
            "Power off the disk-file Linux, put the phone in DFU mode, then run `scripts/recover-ios.sh`.",
            "This restores the latest signed iOS for iPhone12,8 (currently iOS 27.3.1, 24C101). It is not a return to iOS 26.5.",
            "Internal partitions stay as they were. This is the safest repeatable test.",
        ],
    },
    {
        "title": "Recovery after an internal install (destructive)",
        "steps": [
            "Put the phone in DFU mode. If the trigger needs pwned DFU, use a verified route; on A13 that needs an RP2350 board.",
            "Run `scripts/recover-ios.sh` and follow the Apple signing result.",
            "Apple no longer signs iOS 26.5. A matching local BuildManifest is not permission to restore an unsigned build.",
            "Saved SHSH blobs cannot restore iOS 26.5 on A12 or newer because SEP and baseband must be signed at restore time.",
            "If `idevicerestore` stops, collect logs and read `docs/RECOVERY.md` before trying again.",
        ],
    },
    {
        "title": "If Linux boots but the desktop fails",
        "steps": [
            "Press Ctrl-Alt-F2 for a text console or use the serial console.",
            "Run `scripts/collect-logs.sh` and check `dmesg` for apple_z2, brcmfmac, nvme and simpledrm.",
            "Boot the RAM session again. Do not erase internal storage to test a desktop configuration.",
            "Re-run `scripts/provision-desktop.sh` only when the Linux session is running and on Wi-Fi.",
        ],
    },
    {
        "title": "Path B (retain iOS) rollback",
        "steps": [
            "A tethered downgrade to iOS 13.4-16.6.1 is not a return to iOS 26.5. It needs an RP2350 board on every boot and loses passcode/Touch ID, the Home Button and (on iOS 14-15) activation.",
            "To leave a downgraded iOS, restore the latest signed IPSW in DFU with `scripts/recover-ios.sh` or Finder/Apple Devices.",
            "The safest Path B choice is to leave iOS 26.5 untouched.",
        ],
    },
    {
        "title": "Useful read-only commands",
        "steps": [
            "`se2020-linux status` - phone gate status and the next gate.",
            "`se2020-linux diag` - read-only device, controller and tool diagnostics.",
            "`se2020-linux qualify` - this one-click read-only qualification report.",
            "`se2020-linux capabilities` - physically verified versus experimental capabilities.",
            "`se2020-linux options` - OS options ranked by evidence.",
            "`lsusb -v -d 05ac:1227` - check the DFU serial for CPID:8030 and PWND:[usbliter8].",
            "`sudo insmod pc-trigger/se2020_xhci.ko mode=2` - diagnostic address only; requires explicit approval and is never run by this tool.",
        ],
    },
]


def recovery_text() -> str:
    lines = ["Recovery instructions", "====================="]
    for section in RECOVERY_STEPS:
        lines.append("")
        lines.append(section["title"])
        lines.append("-" * len(section["title"]))
        for step in section["steps"]:
            lines.append(f"* {step}")
    return "\n".join(lines)


def _gates_view(root: Path) -> dict[str, Any]:
    try:
        gates = load(root)
    except StateError as exc:
        return {"error": str(exc), "rows": [], "blockers": list(
            ("pwned-dfu", "ram-touch", "ram-wifi", "ram-storage", "disk-desktop")),
            "install_reason": f"state file error: {exc}", "next": "pwned-dfu",
            "next_test": GATES["pwned-dfu"].phone_test, "recorded": False}
    nxt = next_gate(gates)
    return {
        "rows": status_rows(gates),
        "blockers": list(install_blockers(gates)),
        "install_reason": install_gate_reason(gates),
        "next": nxt,
        "next_test": GATES[nxt].phone_test if nxt else "",
        "recorded": any(isinstance(v, dict) and v.get("status") == "pass" for v in gates.values()),
    }


def _doctor(root: Path) -> dict[str, Any]:
    script = root / "host" / "doctor.sh"
    if not script.exists():
        return {"ran": False, "returncode": None, "output": "host/doctor.sh is missing"}
    env = {**os.environ, "PATH": f"{Path.home() / '.local' / 'bin'}:{os.environ.get('PATH', '')}"}
    try:
        proc = subprocess.run(["bash", str(script)], capture_output=True, text=True,
                              timeout=30, env=env)
    except Exception as exc:  # noqa: BLE001 - report the failure, do not raise
        return {"ran": False, "returncode": None, "output": f"doctor failed: {exc}"}
    output = (proc.stdout + proc.stderr).strip()
    return {"ran": True, "returncode": proc.returncode, "output": output[-4000:]}


def run_qualification(
    root: Path | str | None = None,
    *,
    save: bool = True,
    run_build: bool = True,
    run_doctor: bool = True,
    sysfs: str | None = None,
) -> dict[str, Any]:
    base = Path(root) if root else Path(os.environ.get("SE2020_ROOT", ROOT))
    sysfs_root = sysfs or os.environ.get("SE2020_SYSFS", "/sys")
    stamp = datetime.now(timezone.utc)

    report = diag.full_report(sysfs_root)
    snapshot = diag.redact_snapshot(report["snapshot"])
    compat = report["compatibility"]
    self_test_rows = diag.self_test()
    self_passed = sum(1 for row in self_test_rows if row.get("ok"))
    build = diag.build_check(base) if run_build else {
        "payload_test": {"ok": False, "output": "skipped by request"},
        "module": {"attempted": False, "ok": False, "output": "skipped by request"},
        "module_loaded": os.path.isdir("/sys/module/se2020_xhci"),
    }
    doctor = _doctor(base) if run_doctor else {"ran": False, "returncode": None,
                                               "output": "skipped by request"}
    gates = _gates_view(base)
    ranked = options.rank()
    caps = capabilities.grouped()

    warnings: list[str] = []
    if self_passed != len(self_test_rows):
        warnings.append(f"simulated device self-tests: {self_passed}/{len(self_test_rows)} passed")
    if not build.get("payload_test", {}).get("ok"):
        warnings.append("payload test did not pass")
    if not build.get("module", {}).get("ok"):
        warnings.append("kernel module compile check did not pass")
    if doctor.get("ran") and doctor.get("returncode") not in (0, None):
        warnings.append("host doctor reported missing host tools")
    if gates.get("blockers"):
        warnings.append("install gates still locked: " + ", ".join(gates["blockers"]))

    iphone = snapshot.get("iphone", {})
    lines: list[str] = []
    lines.append("Wimblton qualification report (read-only)")
    lines.append("==========================================")
    lines.append(f"Generated: {stamp.isoformat(timespec='seconds')}")
    lines.append("No module was loaded, no USB controller was reset, no phone storage was written.")
    lines.append("")
    lines.append("Summary")
    lines.append("-------")
    lines.append(f"Device: {iphone.get('label')} — {iphone.get('next_step')}")
    lines.append(f"Install gate: {gates.get('install_reason')}")
    lines.append(f"Next phone gate: {gates.get('next') or 'none'} {('- ' + gates.get('next_test', '')) if gates.get('next_test') else ''}")
    lines.append(f"Simulated device self-tests: {self_passed}/{len(self_test_rows)} passed")
    lines.append(f"Payload test: {'ok' if build.get('payload_test', {}).get('ok') else 'FAILED / not run'}")
    lines.append(f"Kernel module compile: {'ok (not loaded)' if build.get('module', {}).get('ok') else 'not built'}")
    lines.append(f"Module loaded: {build.get('module_loaded')}")
    lines.append("Warnings: " + ("; ".join(warnings) if warnings else "none"))
    lines.append("")
    lines.append(diag.format_report(snapshot, compat, redact=True))
    lines.append("")
    lines.append("Simulated USB device self-tests")
    lines.append("------------------------------")
    for row in self_test_rows:
        lines.append(f"{'ok  ' if row['ok'] else 'FAIL'} {row['name']} — {row['detail']}")
    lines.append("")
    lines.append("Build check (compile only, never loaded)")
    lines.append("---------------------------------------")
    lines.append(f"Payload test: {'ok' if build['payload_test'].get('ok') else 'FAILED'} — {build['payload_test'].get('output', '')}")
    lines.append(f"Module: {'ok' if build['module'].get('ok') else 'not built'} — {str(build['module'].get('output', ''))[-1200:]}")
    lines.append(f"Module currently loaded: {build.get('module_loaded')}")
    lines.append("")
    lines.append("Host doctor (informational; never touches the phone)")
    lines.append("---------------------------------------------------")
    lines.append(doctor.get("output", ""))
    lines.append("")
    lines.append("Capability split: physically verified versus experimental")
    lines.append("---------------------------------------------------------")
    lines.append(capabilities.summary_text())
    lines.append("")
    lines.append("Phone gates")
    lines.append("-----------")
    for row in gates.get("rows", []):
        lines.append(f"{row['name']:16} {row['label']}")
    if gates.get("error"):
        lines.append(f"state error: {gates['error']}")
    lines.append("")
    lines.append("Operating-system options (evidence ranking)")
    lines.append("------------------------------------------")
    lines.append(options.summary_text())
    lines.append("")
    lines.append(recovery_text())
    lines.append("")
    lines.append("What this report does not prove")
    lines.append("--------------------------------")
    lines.append("A host scan, simulated sysfs, CI or a compile check is not a hardware result.")
    lines.append("Pwned DFU, RAM touch, RAM Wi-Fi, RAM storage, the disk-file desktop and the")
    lines.append("internal install remain PHONE TEST REQUIRED until recorded with `se2020-linux record`.")
    text = "\n".join(lines).rstrip() + "\n"

    path = ""
    json_path = ""
    if save:
        logs = base / "logs"
        logs.mkdir(parents=True, exist_ok=True)
        name = "qualify-" + stamp.strftime("%Y%m%d-%H%M%S")
        text_path = logs / f"{name}.txt"
        text_path.write_text(text, encoding="utf-8")
        data_path = logs / f"{name}.json"
        data_path.write_text(json.dumps({
            "generated": stamp.isoformat(timespec="seconds"),
            "device_mode": iphone.get("mode"),
            "warnings": warnings,
            "self_test": {"passed": self_passed, "total": len(self_test_rows)},
            "payload_test_ok": bool(build.get("payload_test", {}).get("ok")),
            "module_ok": bool(build.get("module", {}).get("ok")),
            "module_loaded": build.get("module_loaded"),
            "gates": {"blockers": gates.get("blockers", []), "next": gates.get("next")},
            "options": [{"rank": i["rank"], "id": i["id"], "name": i["name"],
                         "status": i["status"], "score": i["score"]} for i in ranked],
            "capabilities": {key: [item["id"] for item in items] for key, items in caps.items()},
            "recovery_titles": [section["title"] for section in RECOVERY_STEPS],
        }, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        try:
            path = str(text_path.relative_to(base))
            json_path = str(data_path.relative_to(base))
        except ValueError:
            path, json_path = str(text_path), str(data_path)

    return {
        "ok": self_passed == len(self_test_rows),
        "warnings": warnings,
        "path": path,
        "json_path": json_path,
        "text": text,
        "self_test": {"passed": self_passed, "total": len(self_test_rows), "rows": self_test_rows},
        "build": build,
        "gates": gates,
        "recovery_steps": RECOVERY_STEPS,
        "device_mode": iphone.get("mode"),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="One-click read-only Wimblton qualification and recovery report.",
    )
    parser.add_argument("--no-save", action="store_true", help="print the report only; write no files")
    parser.add_argument("--json", action="store_true", help="print JSON instead of the text report")
    parser.add_argument("--no-build", action="store_true", help="skip the compile check")
    parser.add_argument("--no-doctor", action="store_true", help="skip host/doctor.sh")
    parser.add_argument("--strict", action="store_true", help="exit 3 when warnings are present")
    args = parser.parse_args(argv)

    result = run_qualification(save=not args.no_save, run_build=not args.no_build,
                               run_doctor=not args.no_doctor)
    if args.json:
        data = {key: value for key, value in result.items() if key != "text"}
        print(json.dumps(data, indent=2, sort_keys=True, default=str))
    else:
        print(result["text"], end="")
        if result["path"]:
            print(f"\nSaved: {result['path']} and {result['json_path']}")
    if args.strict and result["warnings"]:
        return 3
    return 0 if result["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
