#!/usr/bin/env python3
"""Non-destructive host and iPhone diagnostics for the iPhone SE 2020 project.

This module reads sysfs and installed tools only. It never sends USB control
requests, never loads modules, never resets USB controllers and never writes to
the phone. It is safe to run while the phone is connected in any mode.

Mode classification:
  none        no Apple USB device is present
  normal      iPhone in iOS mode (05ac:12a8), trusted or locked
  recovery    iPhone in Recovery Mode (05ac:1281/1280/1282/1283)
  dfu         iPhone in plain DFU mode (05ac:1227) without PWND tag
  pwned_dfu   iPhone in DFU mode whose USB serial has CPID:8030 and PWND:[usbliter8]
  other_apple another Apple USB product

A sysfs root can be injected for tests; the default is /sys on this host.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Callable, Iterable

ROOT = Path(__file__).resolve().parent.parent

APPLE_VENDOR = "05ac"
MODE_PIDS = {
    "12a8": "normal",
    "1280": "recovery",
    "1281": "recovery",
    "1282": "recovery",
    "1283": "recovery",
    "1227": "dfu",
}

MODE_LABEL = {
    "none": "No Apple USB device",
    "normal": "Normal iOS mode (05ac:12a8)",
    "recovery": "Recovery Mode (05ac:1281)",
    "dfu": "DFU mode, not pwned (05ac:1227)",
    "pwned_dfu": "Pwned DFU: CPID:8030 PWND:[usbliter8]",
    "other_apple": "Other Apple USB device",
}

MODE_NEXT_STEP = {
    "none": "Connect the iPhone with a USB data cable.",
    "normal": "iOS mode. Run scripts/guide-dfu.sh to prepare DFU mode, or back up first.",
    "recovery": "Recovery Mode. Run scripts/guide-dfu.sh to move to DFU without a restore.",
    "dfu": "Plain DFU. The PC-only trigger can be attempted only with explicit approval.",
    "pwned_dfu": "Pwned DFU confirmed. The RAM hardware-check is the next phone gate.",
    "other_apple": "Not an iPhone SE 2020 mode used by this project.",
}

# PCI IDs of xHCI controllers with known limits relevant to the experimental
# short-Setup trigger. Values come from the Linux xhci-pci driver history.
XHCI_QUIRKS = {
    "1b21:1242": (
        "ASM1142: the Linux xhci-pci driver applies XHCI_NO_64BIT_SUPPORT because "
        "this controller misreports 64-bit DMA. Treat short-Setup behaviour as "
        "unverified on this controller."
    ),
    "1b21:2142": (
        "ASM2142: same ASMedia family as the ASM1142. Short-Setup behaviour is "
        "unverified."
    ),
    "8086:a36d": "Intel Cannon Lake xHCI. Short-Setup behaviour is unverified.",
}

_BDD_RE = re.compile(r"^[0-9a-f]{4}:[0-9a-f]{2}:[0-9a-f]{2}\.[0-7]$")


def _read(path: str, default: str | None = None) -> str | None:
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            return handle.read().strip()
    except OSError:
        return default


def _read_bytes(path: str) -> bytes | None:
    try:
        with open(path, "rb") as handle:
            return handle.read()
    except OSError:
        return None


def _realpath(path: str) -> str:
    try:
        return os.path.realpath(path)
    except OSError:
        return path


def _parse_serial_text(text: str) -> dict[str, str]:
    """Extract CPID and PWND tags from a USB serial string."""
    info: dict[str, str] = {}
    match = re.search(r"CPID:([0-9A-Fa-f]+)", text, re.IGNORECASE)
    if match:
        info["cpid"] = match.group(1).upper()
    match = re.search(r"PWND:\[([^\]]+)\]", text, re.IGNORECASE)
    if match:
        info["pwnd"] = match.group(1)
    match = re.search(r"ECID:([0-9A-Fa-f]+)", text, re.IGNORECASE)
    if match:
        info["has_ecid"] = "yes"
    return info


def _serial_from_lsusb() -> str:
    """Fallback for a DFU serial when sysfs 'serial' is empty."""
    if not shutil.which("lsusb"):
        return ""
    try:
        out = subprocess.run(
            ["lsusb", "-v", "-d", "05ac:1227"],
            capture_output=True, text=True, timeout=5,
        ).stdout
    except Exception:
        return ""
    for line in out.splitlines():
        if "iSerial" in line:
            parts = line.split()
            if parts:
                return parts[-1]
    return ""


def find_pci_ancestor(path: str) -> str | None:
    """Return the PCI BDF of the controller that owns a sysfs device path."""
    current = _realpath(path)
    for _ in range(16):
        name = os.path.basename(current)
        if _BDD_RE.match(name):
            return name
        parent = os.path.dirname(current)
        if parent == current:
            break
        current = parent
    return None


def pci_info(sysfs: str, bdf: str | None) -> dict[str, Any] | None:
    if not bdf:
        return None
    base = os.path.join(sysfs, "bus", "pci", "devices", bdf)
    if not os.path.isdir(base):
        return None
    vendor = _read(os.path.join(base, "vendor"), "")
    device = _read(os.path.join(base, "device"), "")
    cls = _read(os.path.join(base, "class"), "")
    driver_link = os.path.join(base, "driver")
    driver = os.path.basename(_realpath(driver_link)) if os.path.exists(driver_link) else ""
    info: dict[str, Any] = {
        "bdf": bdf,
        "vendor": vendor,
        "device": device,
        "pci_id": f"{vendor.replace('0x', '')}:{device.replace('0x', '')}",
        "class": cls,
        "is_xhci": cls.lower() == "0x0c0330",
        "driver": driver,
        "quirk": XHCI_QUIRKS.get(f"{vendor.replace('0x', '')}:{device.replace('0x', '')}", ""),
    }
    return info


def read_usb_devices(sysfs: str = "/sys") -> list[dict[str, Any]]:
    """Read every USB device under sysfs without touching the hardware."""
    devices: list[dict[str, Any]] = []
    for vendor_path in sorted(glob.glob(os.path.join(sysfs, "bus", "usb", "devices", "*", "idVendor"))):
        dev_dir = os.path.dirname(vendor_path)
        vendor = _read(os.path.join(dev_dir, "idVendor"), "")
        product = _read(os.path.join(dev_dir, "idProduct"), "") or ""
        serial = _read(os.path.join(dev_dir, "serial"), "") or ""
        if not vendor or not product:
            continue
        device: dict[str, Any] = {
            "sysfs": dev_dir,
            "name": os.path.basename(dev_dir),
            "vendor": vendor,
            "product": product,
            "usb_id": f"{vendor}:{product}",
            "vendor_name": _read(os.path.join(dev_dir, "manufacturer"), "") or "",
            "product_name": _read(os.path.join(dev_dir, "product"), "") or "",
            "serial": serial,
            "speed_mbps": _read(os.path.join(dev_dir, "speed"), ""),
            "usb_version": _read(os.path.join(dev_dir, "version"), ""),
            "busnum": _read(os.path.join(dev_dir, "busnum"), ""),
            "devnum": _read(os.path.join(dev_dir, "devnum"), ""),
            "devpath": _read(os.path.join(dev_dir, "devpath"), ""),
            "bcd_device": _read(os.path.join(dev_dir, "bcdDevice"), ""),
        }
        bdf = find_pci_ancestor(dev_dir)
        device["controller"] = bdf
        device["pci"] = pci_info(sysfs, bdf)
        device["device_node"] = _device_node(sysfs, device)
        devices.append(device)
    return devices


def _device_node(sysfs: str, device: dict[str, Any]) -> dict[str, Any]:
    busnum = device.get("busnum", "")
    devnum = device.get("devnum", "")
    node = os.path.normpath(os.path.join(sysfs, "..", "dev", "bus", "usb", busnum.zfill(3), devnum.zfill(3)))
    result: dict[str, Any] = {"path": node, "exists": os.path.exists(node)}
    if result["exists"]:
        result["readable"] = os.access(node, os.R_OK)
        result["writable"] = os.access(node, os.W_OK)
    return result


def classify_usb_device(device: dict[str, Any], serial_override: str | None = None) -> dict[str, Any]:
    vendor = device.get("vendor", "")
    product = device.get("product", "")
    serial = serial_override if serial_override is not None else device.get("serial", "")
    tags = _parse_serial_text(serial)
    if vendor != APPLE_VENDOR:
        mode = "none"
    elif product == "1227":
        if tags.get("pwnd", "").lower() == "usbliter8" and tags.get("cpid") == "8030":
            mode = "pwned_dfu"
        elif tags.get("pwnd"):
            mode = "dfu"
        else:
            mode = "dfu"
    else:
        mode = MODE_PIDS.get(product, "other_apple")
    return {
        "mode": mode,
        "label": MODE_LABEL[mode],
        "next_step": MODE_NEXT_STEP[mode],
        "cpid": tags.get("cpid", ""),
        "pwnd": tags.get("pwnd", ""),
        "serial_has_ecid": tags.get("has_ecid", ""),
        "usb_id": f"{vendor}:{product}",
    }


def detect_iphone(sysfs: str = "/sys", serial_override: str | None = None) -> dict[str, Any]:
    """Detect the Apple iPhone on USB and classify its current mode."""
    apple = [d for d in read_usb_devices(sysfs) if d.get("vendor") == APPLE_VENDOR]
    if not apple:
        return {
            "present": False,
            "mode": "none",
            "label": MODE_LABEL["none"],
            "next_step": MODE_NEXT_STEP["none"],
            "device": None,
        }
    # Prefer the phone, then DFU, then any Apple device.
    def rank(dev: dict[str, Any]) -> tuple[int, str]:
        if dev.get("product") == "1227":
            return (0, dev.get("name", ""))
        if dev.get("product") == "12a8":
            return (1, dev.get("name", ""))
        return (2, dev.get("name", ""))
    device = sorted(apple, key=rank)[0]
    serial = device.get("serial", "")
    if serial_override is not None:
        serial = serial_override
    elif device.get("product") == "1227":
        # The PWND tag is the DFU USB serial string. sysfs usually exposes it
        # as 'serial' when it is present and readable.
        if not serial:
            serial = _serial_from_lsusb()
    classified = classify_usb_device(device, serial)
    return {
        "present": True,
        "mode": classified["mode"],
        "label": classified["label"],
        "next_step": classified["next_step"],
        "cpid": classified["cpid"],
        "pwnd": classified["pwnd"],
        "usb_id": classified["usb_id"],
        "device": {**device, "serial": serial},
    }


IOS_INFO_KEYS = (
    "ProductType", "ProductVersion", "BuildVersion", "HardwareModel",
    "CPUArchitecture", "DeviceClass", "DeviceName",
)


def query_ios_info(iphone: dict[str, Any], runner: Callable[..., Any] | None = None) -> dict[str, Any]:
    """Read-only libimobiledevice query for model and firmware.

    Only whitelisted, non-secret fields are kept. Serial, UDID and ECID are
    never returned. This works only when iOS is running and the PC is trusted.
    """
    if not iphone.get("present") or iphone.get("mode") != "normal":
        return {"available": False, "fields": {},
                "reason": "ideviceinfo needs the phone in normal iOS mode"}
    if not _which("ideviceinfo"):
        return {"available": False, "fields": {},
                "reason": "ideviceinfo is not installed (run host/setup-wimbledon.sh)"}
    run = runner or subprocess.run
    try:
        proc = run(["ideviceinfo"], capture_output=True, text=True, timeout=8)
    except Exception as exc:  # noqa: BLE001 - any tool failure is reported, not raised
        return {"available": False, "fields": {}, "reason": f"ideviceinfo failed: {exc}"}
    if getattr(proc, "returncode", 1) != 0:
        return {"available": False, "fields": {},
                "reason": "ideviceinfo returned no data (phone locked or not trusted)"}
    fields: dict[str, str] = {}
    for line in str(getattr(proc, "stdout", "")).splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        key = key.strip()
        if key in IOS_INFO_KEYS:
            fields[key] = value.strip()
    return {
        "available": bool(fields),
        "fields": fields,
        "reason": "" if fields else "no expected fields returned",
    }


def pci_usb_controllers(sysfs: str = "/sys") -> list[dict[str, Any]]:
    controllers: list[dict[str, Any]] = []
    for cls_path in sorted(glob.glob(os.path.join(sysfs, "bus", "pci", "devices", "*", "class"))):
        cls = _read(cls_path, "") or ""
        if cls.lower() != "0x0c0330":
            continue
        bdf = os.path.basename(os.path.dirname(cls_path))
        info = pci_info(sysfs, bdf)
        if info:
            controllers.append(info)
    return controllers


def _which(name: str) -> bool:
    return shutil.which(name) is not None


def host_snapshot(sysfs: str = "/sys") -> dict[str, Any]:
    """Read-only host report: OS, kernel, tools, controllers, phones."""
    uname = os.uname()
    release = uname.release
    os_release = _read("/etc/os-release", "") or ""
    distro: dict[str, str] = {}
    for line in os_release.splitlines():
        if "=" in line:
            key, value = line.split("=", 1)
            distro[key] = value.strip().strip('"')
    headers = Path(f"/lib/modules/{release}/build")
    tools = {
        name: _which(name)
        for name in (
            "gcc", "make", "dkms", "git", "curl", "python3", "jq",
            "shellcheck", "lsusb", "lspci", "udevadm",
            "ideviceinfo", "idevicepair", "idevicebackup2", "idevicerestore", "podman",
            "qemu-aarch64-static", "orchard", "pkexec", "sudo",
        )
    }
    controllers = pci_usb_controllers(sysfs)
    iphone = detect_iphone(sysfs)
    usb_devices = read_usb_devices(sysfs)
    backup_tools = {name: tools.get(name, False) for name in (
        "idevicebackup2", "ideviceinfo", "idevicepair", "idevicerestore",
    )}
    backup_tools["idevicebackup2"] = _which("idevicebackup2")
    udev_rules = []
    for pattern in ("/etc/udev/rules.d/*.rules", "/usr/lib/udev/rules.d/*.rules", "/lib/udev/rules.d/*.rules"):
        for path in glob.glob(pattern):
            if "apple" in os.path.basename(path).lower() or "usbmux" in os.path.basename(path).lower():
                udev_rules.append(path)
    return {
        "hostname": uname.nodename,
        "kernel": release,
        "arch": uname.machine,
        "distro": distro,
        "virtualization": _read("/sys/class/dmi/id/sys_vendor", "") or "",
        "usb_sysfs_present": os.path.isdir(os.path.join(sysfs, "bus", "usb", "devices"))
            and bool(glob.glob(os.path.join(sysfs, "bus", "usb", "devices", "*"))),
        "kernel_headers": headers.exists(),
        "kernel_headers_path": str(headers),
        "tools": tools,
        "backup_tools": backup_tools,
        "udev_rules": sorted(set(udev_rules)),
        "controllers": controllers,
        "iphone": iphone,
        "ios_info": query_ios_info(iphone),
        "usb_devices": usb_devices,
    }


def assess_trigger_compatibility(controllers: Iterable[dict[str, Any]]) -> dict[str, Any]:
    items: list[dict[str, Any]] = []
    for ctrl in controllers:
        notes = []
        if ctrl.get("is_xhci"):
            notes.append("xHCI controller. The experimental PC-only trigger can target it.")
        else:
            notes.append("Not an xHCI controller; the trigger does not support it.")
        if ctrl.get("driver"):
            notes.append(f"Bound to driver '{ctrl['driver']}'. Loading the trigger unbinds it briefly.")
        else:
            notes.append("No kernel driver is bound.")
        if ctrl.get("quirk"):
            notes.append(ctrl["quirk"])
        items.append({
            "bdf": ctrl.get("bdf"),
            "pci_id": ctrl.get("pci_id"),
            "driver": ctrl.get("driver"),
            "notes": notes,
        })
    verdict = "unavailable"
    summary = "No xHCI controller was found in sysfs."
    if items:
        verdict = "experimental"
        summary = (
            "xHCI controller present. Short Setup Stage TRB delivery is not verified "
            "on any xHCI controller. Treat the PC-only trigger as untested until "
            "pwned DFU is observed and recorded."
        )
    return {"verdict": verdict, "summary": summary, "controllers": items}


def build_check(root: Path | str | None = None) -> dict[str, Any]:
    """Compile the payload test, and optionally the module, without loading it."""
    base = Path(root) if root else ROOT
    result: dict[str, Any] = {"payload_test": {}, "module": {}, "module_loaded": None}
    cc = shutil.which("cc") or shutil.which("gcc")
    test_src = base / "pc-trigger" / "tests" / "test_t8030.c"
    if cc and test_src.exists():
        out = Path(os.environ.get("TMPDIR", "/tmp")) / "se2020_test_payloads"
        proc = subprocess.run(
            [cc, "-std=gnu11", "-Wall", "-Wextra", "-I", str(base / "pc-trigger"),
             "-o", str(out), str(test_src)],
            capture_output=True, text=True, timeout=60,
        )
        if proc.returncode == 0:
            run = subprocess.run([str(out)], capture_output=True, text=True, timeout=30)
            result["payload_test"] = {"ok": run.returncode == 0, "output": (run.stdout + run.stderr).strip()}
            try:
                out.unlink()
            except OSError:
                pass
        else:
            result["payload_test"] = {"ok": False, "output": (proc.stdout + proc.stderr).strip()}
    else:
        result["payload_test"] = {"ok": False, "output": "C compiler or test source missing"}
    result["module_loaded"] = os.path.isdir("/sys/module/se2020_xhci")
    make = shutil.which("make")
    release = os.uname().release
    native = Path(f"/lib/modules/{release}/build")
    isolated = base / "build" / "kernel-env" / release / "sysroot" / "usr" / "src" / f"linux-headers-{release}"
    kdir = None
    source = ""
    if (native / "Makefile").exists():
        kdir, source = native, "installed kernel headers"
    elif (isolated / "Makefile").exists():
        kdir, source = isolated, "isolated kernel headers (build/kernel-env)"
    if make and kdir is not None:
        proc = subprocess.run(
            [make, "-C", str(kdir), f"M={base / 'pc-trigger'}", f"KERNELRELEASE={release}",
             "W=1", "modules"],
            capture_output=True, text=True, timeout=300,
        )
        result["module"] = {
            "attempted": True,
            "ok": proc.returncode == 0,
            "source": source,
            "kdir": str(kdir),
            "output": (proc.stdout + proc.stderr).strip()[-2000:],
        }
    else:
        result["module"] = {
            "attempted": False,
            "ok": False,
            "output": (
                f"Kernel headers not found at {native} or {isolated}; run "
                f"scripts/kernel-build-env.sh --build or install linux-headers-{release}."
            ),
        }
    return result


def redact_iphone(iphone: dict[str, Any]) -> dict[str, Any]:
    """Return a copy with the USB serial and ECID removed."""
    copy = dict(iphone)
    if isinstance(copy.get("device"), dict):
        dev = dict(copy["device"])
        if dev.get("serial"):
            dev["serial"] = "<redacted>"
        copy["device"] = dev
    return copy


def redact_snapshot(snapshot: dict[str, Any]) -> dict[str, Any]:
    """Redact the iPhone serial/ECID and every USB serial in a host snapshot."""
    copy = dict(snapshot)
    copy["iphone"] = redact_iphone(snapshot.get("iphone", {}))
    devices: list[dict[str, Any]] = []
    for device in snapshot.get("usb_devices", []):
        item = dict(device)
        if item.get("serial"):
            item["serial"] = "<redacted>"
        devices.append(item)
    copy["usb_devices"] = devices
    return copy


def format_report(snapshot: dict[str, Any], compat: dict[str, Any] | None = None,
                  redact: bool = False) -> str:
    lines: list[str] = []
    distro = snapshot.get("distro", {})
    lines.append("iPhone SE 2020 (D79/A13) diagnostics — read-only")
    lines.append("=" * 52)
    lines.append(f"Host: {snapshot.get('hostname')}  {distro.get('PRETTY_NAME', 'unknown Linux')}")
    lines.append(f"Kernel: {snapshot.get('kernel')}  Arch: {snapshot.get('arch')}  Vendor: {snapshot.get('virtualization') or 'unknown'}")
    lines.append(f"USB sysfs visible: {'yes' if snapshot.get('usb_sysfs_present') else 'no (no USB bus in this environment)'}")
    lines.append("")
    iphone = snapshot.get("iphone", {})
    if redact:
        iphone = redact_iphone(iphone)
    lines.append("Device")
    lines.append("------")
    lines.append(f"State: {iphone.get('label')}")
    if iphone.get("present"):
        dev = iphone.get("device") or {}
        lines.append(f"USB ID: {iphone.get('usb_id')}  sysfs name: {dev.get('name')}")
        lines.append(f"Product: {dev.get('product_name') or 'unknown'}  Manufacturer: {dev.get('vendor_name') or 'unknown'}")
        lines.append(f"Serial: {dev.get('serial') or '(none)'}")
        lines.append(f"Speed: {dev.get('speed_mbps') or '?'} Mbps  USB version: {dev.get('usb_version') or '?'}")
        lines.append(f"Bus: {dev.get('busnum') or '?'}  Device: {dev.get('devnum') or '?'}  Path: {dev.get('devpath') or '?'}")
        if iphone.get("cpid"):
            lines.append(f"CPID: {iphone.get('cpid')}  PWND: {iphone.get('pwnd') or '(none)'}")
        node = dev.get("device_node") or {}
        if node.get("exists"):
            lines.append(
                f"Device node: {node.get('path')}  readable={node.get('readable')}  writable={node.get('writable')}"
            )
        else:
            lines.append(f"Device node: {node.get('path', 'unknown')} (not present)")
        ctrl = dev.get("controller")
        lines.append(f"USB controller: {ctrl or 'unknown'}")
    ios = snapshot.get("ios_info") or {}
    if ios.get("available"):
        fields = ios.get("fields", {})
        lines.append(
            "iOS firmware: " + "  ".join(f"{key}={fields[key]}" for key in IOS_INFO_KEYS if key in fields)
        )
    elif ios.get("reason"):
        lines.append(f"iOS firmware: {ios['reason']}")
    lines.append(f"Next step: {iphone.get('next_step')}")
    lines.append("")
    lines.append("USB controllers (xHCI)")
    lines.append("-----------------------")
    controllers = snapshot.get("controllers", [])
    if not controllers:
        lines.append("No PCI xHCI controller found (expected in a VM/sandbox without a USB bus).")
    for ctrl in controllers:
        lines.append(
            f"{ctrl.get('bdf')}  {ctrl.get('pci_id')}  class={ctrl.get('class')}  driver={ctrl.get('driver') or 'none'}"
        )
        if ctrl.get("quirk"):
            lines.append(f"  note: {ctrl['quirk']}")
    if compat:
        lines.append(f"Trigger compatibility: {compat.get('verdict')} — {compat.get('summary')}")
        for item in compat.get("controllers", []):
            for note in item["notes"]:
                lines.append(f"  {item['bdf']}: {note}")
    lines.append("")
    lines.append("Host tools")
    lines.append("----------")
    tools = snapshot.get("tools", {})
    present = [name for name, ok in tools.items() if ok]
    missing = [name for name, ok in tools.items() if not ok]
    lines.append("Present: " + (", ".join(present) or "none"))
    lines.append("Missing: " + (", ".join(missing) or "none"))
    lines.append(
        f"Kernel headers: {'yes' if snapshot.get('kernel_headers') else 'no'}"
        f" ({snapshot.get('kernel_headers_path')})"
    )
    lines.append(f"udev rules: {', '.join(snapshot.get('udev_rules', [])) or 'none found'}")
    lines.append("")
    lines.append("Other USB devices")
    lines.append("-----------------")
    others = [d for d in snapshot.get("usb_devices", []) if d.get("vendor") != APPLE_VENDOR]
    if not others:
        lines.append("None visible.")
    for dev in others:
        lines.append(
            f"{dev.get('name')}  {dev.get('usb_id')}  {dev.get('product_name') or '(no name)'}  controller={dev.get('controller') or '?'}"
        )
    return "\n".join(lines)


def full_report(sysfs: str = "/sys") -> dict[str, Any]:
    snapshot = host_snapshot(sysfs)
    compat = assess_trigger_compatibility(snapshot.get("controllers", []))
    return {"snapshot": snapshot, "compatibility": compat}


def _fake_device_tree(sysfs: Path, name: str, vendor: str, product: str,
                      serial: str = "", bdf: str | None = "0000:03:00.0",
                      pci_id: tuple[str, str, str] = ("0x1b21", "0x1242", "0x0c0330")) -> None:
    """Create a simulated sysfs USB device and PCI controller for self-tests."""
    if bdf:
        parent = sysfs / "devices" / "pci0000:00" / bdf / "usb3" / name
    else:
        parent = sysfs / "bus" / "usb" / "devices" / name
    parent.mkdir(parents=True, exist_ok=True)
    values = {
        "idVendor": vendor,
        "idProduct": product,
        "serial": serial,
        "manufacturer": "Apple Inc." if vendor == "05ac" else "Other Vendor",
        "product": "iPhone" if vendor == "05ac" else "USB Device",
        "speed": "480",
        "version": " 2.00",
        "busnum": "3",
        "devnum": "4",
        "devpath": "1",
        "bcdDevice": "0100",
    }
    for key, value in values.items():
        (parent / key).write_text(value + "\n", encoding="utf-8")
    link = sysfs / "bus" / "usb" / "devices" / name
    if bdf:
        link.parent.mkdir(parents=True, exist_ok=True)
        if link.is_symlink() or link.exists():
            link.unlink()
        os.symlink(parent, link)
    if bdf:
        pci = sysfs / "bus" / "pci" / "devices" / bdf
        pci.mkdir(parents=True, exist_ok=True)
        (pci / "vendor").write_text(pci_id[0] + "\n", encoding="utf-8")
        (pci / "device").write_text(pci_id[1] + "\n", encoding="utf-8")
        (pci / "class").write_text(pci_id[2] + "\n", encoding="utf-8")
    (sysfs / "bus" / "usb" / "devices").mkdir(parents=True, exist_ok=True)


def self_test() -> list[dict[str, Any]]:
    """Run device-identification checks against simulated sysfs trees.

    Read-only: uses temporary directories only and never opens /sys or USB.
    Returns one result row per scenario, with ok=True or False.
    """
    scenarios: list[tuple[str, dict[str, Any], dict[str, Any]]] = [
        ("no device", {}, {"mode": "none", "present": False}),
        ("normal iOS", {"product": "12a8", "serial": "0000803000000001"},
         {"mode": "normal", "usb_id": "05ac:12a8"}),
        ("recovery 1280", {"product": "1280"}, {"mode": "recovery"}),
        ("recovery 1281", {"product": "1281"}, {"mode": "recovery"}),
        ("recovery 1282", {"product": "1282"}, {"mode": "recovery"}),
        ("recovery 1283", {"product": "1283"}, {"mode": "recovery"}),
        ("plain DFU", {"product": "1227", "serial": "CPID:8030 ECID:0001"},
         {"mode": "dfu", "cpid": "8030", "pwnd": ""}),
        ("pwned DFU", {"product": "1227", "serial": "CPID:8030 ECID:0001 PWND:[usbliter8]"},
         {"mode": "pwned_dfu", "cpid": "8030", "pwnd": "usbliter8"}),
        ("DFU wrong CPID with tag", {"product": "1227", "serial": "CPID:8020 PWND:[usbliter8]"},
         {"mode": "dfu"}),
        ("DFU other PWND tag", {"product": "1227", "serial": "CPID:8030 PWND:[checkm8]"},
         {"mode": "dfu"}),
        ("DFU CPID only", {"product": "1227", "serial": "CPID:8030"}, {"mode": "dfu"}),
        ("other Apple product", {"product": "1337"}, {"mode": "other_apple"}),
        ("non-Apple ignored", {"vendor": "046d", "product": "c52b"}, {"mode": "none"}),
    ]
    rows: list[dict[str, Any]] = []
    for name, device, expected in scenarios:
        with tempfile.TemporaryDirectory(prefix="se2020-selftest-") as tmp:
            sysfs = Path(tmp) / "sys"
            if device:
                _fake_device_tree(sysfs, "3-1", device.get("vendor", APPLE_VENDOR),
                                  device["product"], device.get("serial", ""))
            else:
                (sysfs / "bus" / "usb" / "devices").mkdir(parents=True)
            result = detect_iphone(str(sysfs))
            ok = all(result.get(key) == value for key, value in expected.items())
            if ok and result.get("present"):
                dev = result.get("device") or {}
                ok = dev.get("controller") == "0000:03:00.0" and \
                    (dev.get("pci") or {}).get("pci_id") == "1b21:1242"
            rows.append({"name": f"device: {name}", "ok": ok,
                         "detail": f"mode={result.get('mode')} cpid={result.get('cpid', '')} "
                                   f"pwnd={result.get('pwnd', '')}"})

    # Selection when more than one Apple device is attached.
    with tempfile.TemporaryDirectory(prefix="se2020-selftest-") as tmp:
        sysfs = Path(tmp) / "sys"
        _fake_device_tree(sysfs, "3-1", APPLE_VENDOR, "12a8", "NORMAL")
        _fake_device_tree(sysfs, "3-2", APPLE_VENDOR, "1227", "CPID:8030 PWND:[usbliter8]")
        result = detect_iphone(str(sysfs))
        rows.append({"name": "device: DFU preferred over iOS",
                     "ok": result.get("mode") == "pwned_dfu" and result.get("present"),
                     "detail": f"mode={result.get('mode')}"})
    with tempfile.TemporaryDirectory(prefix="se2020-selftest-") as tmp:
        sysfs = Path(tmp) / "sys"
        _fake_device_tree(sysfs, "3-1", "046d", "c52b", "")
        _fake_device_tree(sysfs, "3-2", APPLE_VENDOR, "12a8", "NORMAL")
        result = detect_iphone(str(sysfs))
        rows.append({"name": "device: non-Apple device skipped",
                     "ok": result.get("mode") == "normal",
                     "detail": f"mode={result.get('mode')}"})

    # Controller inventory and quirk reporting.
    with tempfile.TemporaryDirectory(prefix="se2020-selftest-") as tmp:
        sysfs = Path(tmp) / "sys"
        _fake_device_tree(sysfs, "3-1", APPLE_VENDOR, "12a8", "NORMAL")
        _fake_device_tree(sysfs, "2-1", "046d", "c52b", "", bdf="0000:00:14.0",
                          pci_id=("0x8086", "0xa36d", "0x0c0330"))
        snap = host_snapshot(str(sysfs))
        ids = [c["pci_id"] for c in snap["controllers"]]
        rows.append({"name": "host: two xHCI controllers found",
                     "ok": ids == ["8086:a36d", "1b21:1242"],
                     "detail": "controllers=" + ",".join(ids)})
        compat = assess_trigger_compatibility(snap["controllers"])
        notes = " ".join(n for c in compat["controllers"] for n in c["notes"])
        rows.append({"name": "host: ASM1142 quirk reported",
                     "ok": "ASM1142" in notes and compat["verdict"] == "experimental",
                     "detail": f"verdict={compat['verdict']}"})

    # Redaction must remove every serial and the ECID from machine-readable output.
    with tempfile.TemporaryDirectory(prefix="se2020-selftest-") as tmp:
        sysfs = Path(tmp) / "sys"
        _fake_device_tree(sysfs, "3-1", APPLE_VENDOR, "1227", "CPID:8030 ECID:SECRET123 PWND:[usbliter8]")
        _fake_device_tree(sysfs, "3-2", "046d", "c52b", "DOGGLESERIAL")
        snap = host_snapshot(str(sysfs))
        redacted = json.dumps(redact_snapshot(snap))
        ok = "SECRET123" not in redacted and "DOGGLESERIAL" not in redacted and \
            "<redacted>" in redacted
        rows.append({"name": "redaction: serial and ECID removed", "ok": ok,
                     "detail": "all serial fields replaced" if ok else "secret still present"})

    # Serial override classification (the lsusb fallback path uses the same parser).
    base = {"vendor": APPLE_VENDOR, "product": "1227", "serial": ""}
    rows.append({"name": "serial: lowercase cpid accepted",
                 "ok": classify_usb_device(base, "cpid:8030 pwnd:[usbliter8]")["mode"] == "pwned_dfu",
                 "detail": "case-insensitive CPID"})
    rows.append({"name": "serial: ECID never exposed except has_ecid",
                 "ok": "ecid" not in classify_usb_device(base, "CPID:8030 ECID:ABCDEF"),
                 "detail": "ecid value is not returned"})
    return rows


def watch(sysfs: str = "/sys", interval: float = 0.25,
          on_change: Callable[[dict[str, Any], dict[str, Any]], None] | None = None,
          stop_after: int | None = None, max_seconds: float | None = None,
          exit_on_dfu: bool = False) -> int:
    """Poll USB mode and report changes. Read-only. Returns an exit code."""
    previous: dict[str, Any] | None = None
    changes = 0
    started = time.monotonic()
    while True:
        current = detect_iphone(sysfs)
        if previous is None or current.get("mode") != previous.get("mode") or \
                current.get("usb_id") != previous.get("usb_id"):
            changes += 1
            stamp = time.strftime("%H:%M:%S")
            print(f"[{stamp}] {current.get('label')} — {current.get('next_step')}", flush=True)
            if on_change:
                on_change(previous or {}, current)
            previous = current
            if exit_on_dfu and current.get("mode") in ("dfu", "pwned_dfu"):
                return 0
            if stop_after is not None and changes >= stop_after:
                return 0
        if max_seconds is not None and time.monotonic() - started >= max_seconds:
            return 0
        time.sleep(interval)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Read-only iPhone SE 2020 and host USB/xHCI diagnostics.",
    )
    parser.add_argument("--sysfs", default="/sys", help="sysfs root (tests only)")
    parser.add_argument("--json", action="store_true", help="print JSON")
    parser.add_argument("--device-only", action="store_true", help="print only the device state")
    parser.add_argument("--redact", action="store_true", help="remove the phone serial and ECID from output")
    parser.add_argument("--watch", action="store_true", help="watch USB mode changes in real time")
    parser.add_argument("--wait-dfu", action="store_true", help="watch and exit 0 on DFU or pwned DFU")
    parser.add_argument("--watch-seconds", type=float, default=None, help="stop watching after N seconds")
    parser.add_argument("--interval", type=float, default=0.25, help="watch poll interval in seconds")
    parser.add_argument("--build-check", action="store_true", help="compile the payload test and module (no load)")
    parser.add_argument("--self-test", action="store_true",
                        help="run device-identification checks against simulated sysfs trees (no USB)")
    parser.add_argument("--save-log", nargs="?", const="auto", default=None,
                        help="write the report under logs/ (serial redacted)")
    args = parser.parse_args(argv)

    if args.self_test:
        rows = self_test()
        for row in rows:
            print(f"{'ok  ' if row['ok'] else 'FAIL'} {row['name']} — {row['detail']}")
        passed = sum(1 for row in rows if row["ok"])
        print(f"Simulated device self-test: {passed}/{len(rows)} passed (no USB hardware used)")
        return 0 if passed == len(rows) else 1

    if args.watch or args.wait_dfu:
        return watch(args.sysfs, args.interval, max_seconds=args.watch_seconds,
                     exit_on_dfu=args.wait_dfu)

    report = full_report(args.sysfs)
    if args.build_check:
        report["build"] = build_check()
    if args.json:
        data = report
        if args.redact:
            data = {**report, "snapshot": redact_snapshot(report["snapshot"])}
        print(json.dumps(data, indent=2, sort_keys=True, default=str))
        return 0
    if args.device_only:
        iphone = report["snapshot"]["iphone"]
        if args.redact:
            iphone = redact_iphone(iphone)
        print(f"{iphone.get('mode')}: {iphone.get('label')}")
        print(f"next: {iphone.get('next_step')}")
        return 0
    text = format_report(report["snapshot"], report["compatibility"], redact=args.redact)
    if "build" in report:
        build = report["build"]
        text += "\n\nBuild check (compile only, no module load)\n-------------------------------------------\n"
        if build["module"].get("source"):
            text += f"Headers: {build['module'].get('source')} — {build['module'].get('kdir')}\n"
        text += f"Payload test: {'ok' if build['payload_test'].get('ok') else 'FAILED'} — {build['payload_test'].get('output', '')}\n"
        text += f"Module: {'ok' if build['module'].get('ok') else 'not built'} — {build['module'].get('output', '')[-400:]}\n"
        text += f"Module currently loaded: {build.get('module_loaded')}\n"
    print(text)
    if args.save_log is not None:
        stamp = time.strftime("%Y%m%d-%H%M%S")
        directory = ROOT / "logs"
        directory.mkdir(exist_ok=True)
        name = f"diag-{stamp}.txt" if args.save_log == "auto" else args.save_log
        path = directory / name
        safe = format_report(report["snapshot"], report["compatibility"], redact=True)
        path.write_text(safe + "\n", encoding="utf-8")
        print(f"\nSaved redacted report: {path}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
