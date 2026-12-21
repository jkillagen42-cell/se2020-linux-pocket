"""Simple action launcher for the iPhone SE 2020 Linux pocket computer.

This is not a compatibility checker. It displays the physical-phone gate results
and runs the build, pwn, RAM, disk-file, install and recovery scripts.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from typing import Iterable, Sequence

ROOT = Path(__file__).resolve().parent.parent
if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from gates import (  # noqa: E402
    GATES,
    GateError,
    PHONE_GATE_ORDER,
    install_blockers,
    install_ready,
    next_gate,
    status_rows,
)
from state import (  # noqa: E402
    StateError,
    load,
    record,
    summarize,
)


def _run(script: str, args: Sequence[str] = ()) -> int:
    path = ROOT / script
    if not path.exists():
        print(f"Missing script: {path}", file=sys.stderr)
        return 127
    if not os.access(path, os.X_OK):
        # A fresh checkout may not retain executable bits on every filesystem.
        if path.suffix == ".py":
            return subprocess.call([sys.executable, str(path), *args])
        return subprocess.call(["bash", str(path), *args])
    print(f"\n$ {path} {' '.join(args)}".rstrip())
    return subprocess.call([str(path), *args])


def _run_with_sudo(script: str, args: Sequence[str] = ()) -> int:
    path = ROOT / script
    if not path.exists():
        print(f"Missing script: {path}", file=sys.stderr)
        return 127
    return subprocess.call(["sudo", str(path), *args])


def show_status() -> None:
    try:
        gates = load(ROOT)
    except StateError as exc:
        print(exc, file=sys.stderr)
        return
    print(summarize(gates))
    blockers = install_blockers(gates)
    if blockers:
        print("PHONE TEST REQUIRED: " + ", ".join(blockers))
    else:
        print("All install gates passed. The install still erases iOS.")
    next_name = next_gate(gates)
    if next_name:
        print(f"Next phone action: {next_name} — {GATES[next_name].phone_test}")
    print("\nHost-only development is separate from these phone results.")


def _print_menu() -> None:
    print(
        """
iPhone SE 2020 Linux pocket computer — Wimbledon
--------------------------------------------------
 1  Host doctor (no phone)
 2  Pwn DFU through the PC trigger (phone)
 3  RAM hardware-check (phone; read-only)
 4  Disk-file desktop test (phone; no internal erase)
 5  Install to internal storage (DESTRUCTIVE: ERASES iOS)
 6  Launch installed Linux (phone)
 7  Provision XFCE + Onboard after Linux boots
 8  Collect logs
 9  Record a phone test result
10  Recovery menu
11  Show status
12  Device and host diagnostics (read-only)
13  Watch USB mode until DFU is detected (read-only)
14  Open the graphical project panel (local web page)
15  Open the graphical DFU guide (local web page)
16  Research and feasibility summary (Paths A and B)
17  Operating-system options and evidence ranking
18  Capability split: verified versus experimental
19  One-click read-only qualification and recovery report
 0  Quit

Items marked (phone) require the physical iPhone SE 2020.
The install action is gated until the pwned-DFU, RAM and disk-file tests pass.
"""
    )


def record_interactive() -> None:
    gates = load(ROOT)
    print("Phone gates:")
    for index, name in enumerate(PHONE_GATE_ORDER, 1):
        state = gates.get(name, {}).get("status", "missing")
        print(f"  {index:2}  {name:18} {state}")
    choice = input("Gate number or name: ").strip()
    if choice.isdigit() and 1 <= int(choice) <= len(PHONE_GATE_ORDER):
        name = PHONE_GATE_ORDER[int(choice) - 1]
    else:
        name = choice
    if name not in GATES:
        print("Unknown gate.", file=sys.stderr)
        return
    status = input("pass or fail: ").strip().lower()
    note = input("Observation (optional): ").strip()
    try:
        record(name, status, note, ROOT)
    except GateError as exc:
        print(f"Record rejected: {exc}", file=sys.stderr)
        return
    print(f"Recorded {name}: {status}")


def show_research() -> None:
    import research

    for group in (research.PATH_A, research.PATH_B):
        print(f"\n{group['title']} [{group['status']}]")
        print("  " + group["summary"])
        for item in group["items"]:
            print(f"  - {item['name']}: {item['status']}")
    print("\nPC-only trigger:", research.PC_ONLY_FEASIBILITY["status"])
    print("Full sources: docs/RESEARCH.md")


def show_options() -> None:
    import options

    print(options.summary_text())


def show_capabilities() -> None:
    import capabilities

    print(capabilities.summary_text(), end="")


def show_qualify() -> None:
    import qualify

    result = qualify.run_qualification()
    print(result["text"], end="")
    if result.get("path"):
        print(f"\nSaved: {result['path']} and {result['json_path']}")


def recovery_menu() -> None:
    while True:
        print(
            """
Recovery
--------
 1  Restore latest signed iOS (erases Linux; phone)
 2  Reinstall Linux root filesystem (phone)
 3  Print recovery instructions
 0  Back
"""
        )
        choice = input("> ").strip()
        if choice == "1":
            _run("scripts/recover-ios.sh")
        elif choice == "2":
            _run("scripts/recover-linux.sh")
        elif choice == "3":
            print(f"\nOpen {ROOT / 'docs/RECOVERY.md'}")
        elif choice == "0":
            return
        else:
            print("Unknown choice.")


def menu() -> int:
    while True:
        _print_menu()
        choice = input("Choose: ").strip()
        if choice == "0":
            return 0
        if choice == "1":
            _run("host/doctor.sh")
        elif choice == "2":
            _run("scripts/pwn.sh")
        elif choice == "3":
            _run("scripts/ram-test.sh")
        elif choice == "4":
            _run("scripts/disk-test.sh")
        elif choice == "5":
            _run("scripts/install-internal.sh")
        elif choice == "6":
            _run("scripts/launch.sh")
        elif choice == "7":
            _run("scripts/provision-desktop.sh")
        elif choice == "8":
            _run("scripts/collect-logs.sh")
        elif choice == "9":
            record_interactive()
        elif choice == "10":
            recovery_menu()
        elif choice == "11":
            show_status()
        elif choice == "12":
            _run("launcher/diag.py")
        elif choice == "13":
            _run("launcher/diag.py", ["--watch", "--wait-dfu"])
        elif choice == "14":
            _run("launcher/panel.py")
        elif choice == "15":
            _run("scripts/guide-dfu.sh")
        elif choice == "16":
            show_research()
        elif choice == "17":
            show_options()
        elif choice == "18":
            show_capabilities()
        elif choice == "19":
            show_qualify()
        else:
            print("Unknown choice.")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="se2020-linux",
        description="iPhone SE 2020 Linux pocket computer — action launcher",
    )
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("menu", help="open the action menu")
    sub.add_parser("status", help="show physical-phone gate status")
    status_json = sub.add_parser("status-json", help="print gate status as JSON")
    status_json.add_argument("--results", action="store_true", help="include recorded results")
    rec = sub.add_parser("record", help="record a physical-phone gate result")
    rec.add_argument("gate")
    rec.add_argument("status", choices=["pass", "fail"])
    rec.add_argument("note", nargs="?", default="")
    sub.add_parser("require-install", help="exit 0 only when install gates pass")
    require_gate = sub.add_parser("require-gate", help="exit 0 only when one gate passed")
    require_gate.add_argument("gate")
    sub.add_parser("next", help="show the next phone gate")
    sub.add_parser("doctor", help="run the Wimbledon host doctor")
    sub.add_parser("clear-state", help="clear recorded phone results")
    diag_cmd = sub.add_parser("diag", help="read-only device and host diagnostics")
    diag_cmd.add_argument("--json", action="store_true")
    diag_cmd.add_argument("--device-only", action="store_true")
    diag_cmd.add_argument("--redact", action="store_true")
    diag_cmd.add_argument("--build-check", action="store_true")
    diag_cmd.add_argument("--self-test", action="store_true")
    diag_cmd.add_argument("--watch", action="store_true")
    diag_cmd.add_argument("--wait-dfu", action="store_true")
    diag_cmd.add_argument("--watch-seconds", type=float, default=None)
    diag_cmd.add_argument("--save-log", nargs="?", const="auto", default=None)
    sub.add_parser("panel", help="open the unified graphical project panel")
    sub.add_parser("guide", help="open the graphical DFU guide")
    sub.add_parser("research", help="show research status for both paths")
    sub.add_parser("options", help="show operating-system options ranked by evidence")
    sub.add_parser("capabilities", help="show physically verified versus experimental capabilities")
    qualify_cmd = sub.add_parser("qualify", help="one-click read-only qualification and recovery report")
    qualify_cmd.add_argument("--no-save", action="store_true")
    qualify_cmd.add_argument("--no-build", action="store_true")
    qualify_cmd.add_argument("--no-doctor", action="store_true")
    qualify_cmd.add_argument("--json", action="store_true")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command in (None, "menu"):
        return menu()
    if args.command == "status":
        show_status()
        return 0
    if args.command == "status-json":
        gates = load(ROOT)
        rows = status_rows(gates)
        if args.results:
            print(json.dumps({"gates": gates, "status": rows}, indent=2, sort_keys=True))
        else:
            print(json.dumps(rows, indent=2, sort_keys=True))
        return 0
    if args.command == "record":
        try:
            record(args.gate, args.status, args.note, ROOT)
        except GateError as exc:
            print(f"Record rejected: {exc}", file=sys.stderr)
            return 2
        print(f"Recorded {args.gate}: {args.status}")
        return 0
    if args.command == "require-install":
        gates = load(ROOT)
        if install_ready(gates):
            return 0
        print("Install gated: " + ", ".join(install_blockers(gates)), file=sys.stderr)
        return 2
    if args.command == "require-gate":
        from gates import passed

        gates = load(ROOT)
        if passed(gates, args.gate):
            return 0
        print(f"Gate not passed: {args.gate}", file=sys.stderr)
        return 2
    if args.command == "next":
        gates = load(ROOT)
        name = next_gate(gates)
        if name is None:
            print("No further phone gate is currently available.")
            return 0
        print(name)
        print(GATES[name].phone_test)
        return 0
    if args.command == "doctor":
        return _run("host/doctor.sh")
    if args.command == "diag":
        import diag as diag_mod

        forwarded: list[str] = []
        for flag in ("json", "device_only", "redact", "build_check", "self_test", "watch", "wait_dfu"):
            if getattr(args, flag, False):
                forwarded.append("--" + flag.replace("_", "-"))
        if args.watch_seconds is not None:
            forwarded += ["--watch-seconds", str(args.watch_seconds)]
        if args.save_log is not None:
            forwarded += ["--save-log", args.save_log]
        return diag_mod.main(forwarded)
    if args.command == "panel":
        return _run("launcher/panel.py")
    if args.command == "guide":
        return _run("scripts/guide-dfu.sh")
    if args.command == "research":
        show_research()
        return 0
    if args.command == "options":
        show_options()
        return 0
    if args.command == "capabilities":
        show_capabilities()
        return 0
    if args.command == "qualify":
        import qualify

        forwarded = []
        for flag in ("no_save", "no_build", "no_doctor", "json"):
            if getattr(args, flag, False):
                forwarded.append("--" + flag.replace("_", "-"))
        return qualify.main(forwarded)
    if args.command == "clear-state":
        from state import clear
        clear(ROOT)
        print("Cleared state/results.json")
        return 0
    parser.error("unknown command")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
