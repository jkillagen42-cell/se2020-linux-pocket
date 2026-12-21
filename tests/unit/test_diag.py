import json
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "launcher"))

import diag  # noqa: E402
import panel  # noqa: E402
import research  # noqa: E402


def make_fake_sysfs(root: Path, product=None, serial="", bdf="0000:03:00.0") -> Path:
    """Build a minimal sysfs tree with one xHCI controller and one USB device."""
    sysfs = root / "sys"
    dev = sysfs / "bus" / "usb" / "devices" / "3-1"
    if product is not None:
        dev.mkdir(parents=True)
        (dev / "idVendor").write_text("05ac\n")
        (dev / "idProduct").write_text(product + "\n")
        (dev / "serial").write_text(serial + "\n")
        (dev / "manufacturer").write_text("Apple Inc.\n")
        (dev / "product").write_text("iPhone\n")
        (dev / "speed").write_text("480\n")
        (dev / "version").write_text(" 2.00\n")
        (dev / "busnum").write_text("3\n")
        (dev / "devnum").write_text("4\n")
        (dev / "devpath").write_text("1\n")
        # Real sysfs puts the USB device below the PCI controller and exposes
        # bus/usb/devices/3-1 as a symlink to it.
        tree = sysfs / "devices" / "pci0000:00" / bdf / "usb3" / "3-1"
        tree.mkdir(parents=True)
        for item in dev.iterdir():
            (tree / item.name).write_text(item.read_text())
        for item in dev.iterdir():
            item.unlink()
        dev.rmdir()
        os.symlink(tree, dev)
    pci = sysfs / "bus" / "pci" / "devices" / bdf
    pci.mkdir(parents=True, exist_ok=True)
    (pci / "vendor").write_text("0x1b21\n")
    (pci / "device").write_text("0x1242\n")
    (pci / "class").write_text("0x0c0330\n")
    (sysfs / "bus" / "usb" / "devices").mkdir(parents=True, exist_ok=True)
    return sysfs


class DiagTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)

    def test_no_apple_device(self):
        sysfs = make_fake_sysfs(self.root)
        result = diag.detect_iphone(str(sysfs))
        self.assertFalse(result["present"])
        self.assertEqual(result["mode"], "none")

    def test_normal_ios_mode(self):
        sysfs = make_fake_sysfs(self.root, "12a8", "0000803000000001")
        result = diag.detect_iphone(str(sysfs))
        self.assertEqual(result["mode"], "normal")
        self.assertEqual(result["usb_id"], "05ac:12a8")
        self.assertEqual(result["device"]["controller"], "0000:03:00.0")
        self.assertEqual(result["device"]["pci"]["pci_id"], "1b21:1242")
        self.assertTrue(result["device"]["pci"]["quirk"])

    def test_recovery_mode(self):
        sysfs = make_fake_sysfs(self.root, "1281", "")
        self.assertEqual(diag.detect_iphone(str(sysfs))["mode"], "recovery")

    def test_plain_dfu_is_not_pwned(self):
        sysfs = make_fake_sysfs(self.root, "1227", "CPID:8030 ECID:0001")
        result = diag.detect_iphone(str(sysfs))
        self.assertEqual(result["mode"], "dfu")
        self.assertEqual(result["cpid"], "8030")
        self.assertEqual(result["pwnd"], "")

    def test_pwned_dfu_needs_cpid_and_usbliter8_tag(self):
        sysfs = make_fake_sysfs(self.root, "1227", "CPID:8030 ECID:0001 PWND:[usbliter8]")
        result = diag.detect_iphone(str(sysfs))
        self.assertEqual(result["mode"], "pwned_dfu")
        self.assertEqual(result["pwnd"], "usbliter8")
        other = make_fake_sysfs(self.root / "other", "1227", "CPID:8030 PWND:[checkm8]")
        self.assertEqual(diag.detect_iphone(str(other))["mode"], "dfu")

    def test_redaction_removes_serial(self):
        sysfs = make_fake_sysfs(self.root, "12a8", "0000803000009999")
        snap = diag.host_snapshot(str(sysfs))
        self.assertIn("0000803000009999", diag.format_report(snap, redact=False))
        self.assertNotIn("0000803000009999", diag.format_report(snap, redact=True))
        report = diag.format_report(snap, diag.assess_trigger_compatibility(snap["controllers"]))
        self.assertIn("Normal iOS mode", report)

    def test_controller_assessment_lists_quirk(self):
        sysfs = make_fake_sysfs(self.root, "1227", "")
        snap = diag.host_snapshot(str(sysfs))
        compat = diag.assess_trigger_compatibility(snap["controllers"])
        self.assertEqual(compat["verdict"], "experimental")
        self.assertEqual(compat["controllers"][0]["bdf"], "0000:03:00.0")
        self.assertIn("ASM1142", " ".join(compat["controllers"][0]["notes"]))

    def test_watch_exits_on_dfu(self):
        sysfs = make_fake_sysfs(self.root, "1227", "")
        code = diag.watch(str(sysfs), interval=0.01, exit_on_dfu=True, stop_after=1)
        self.assertEqual(code, 0)

    def test_panel_state_is_redacted_and_has_all_sections(self):
        sysfs = make_fake_sysfs(self.root, "1227", "CPID:8030 ECID:ABCDEF PWND:[usbliter8]")
        with mock.patch.dict(os.environ, {"SE2020_SYSFS": str(sysfs)}):
            state = panel.build_state()
        self.assertEqual(state["device"]["mode"], "pwned_dfu")
        self.assertEqual(state["device"]["device"]["serial"], "<redacted>")
        self.assertNotIn("ABCDEF", json.dumps(state))
        blob = json.dumps(state)
        for key in ("path_a", "path_b", "pc_only", "backup", "gates", "logs"):
            self.assertIn(key, blob)
        self.assertEqual(state["gates"]["blockers"], [
            "pwned-dfu", "ram-touch", "ram-wifi", "ram-storage", "disk-desktop",
        ])
        page = panel.PAGE
        for section in ("sec-device", "sec-host", "sec-dfu", "sec-exploit", "sec-linux",
                        "sec-ios", "sec-backup", "sec-hw", "sec-logs", "sec-status"):
            self.assertIn(section, page)

    def test_research_marks_both_paths_without_claiming_success(self):
        self.assertEqual(research.PATH_A["status"], research.EXPERIMENTAL)
        self.assertEqual(research.PATH_B["status"], research.UNAVAILABLE)
        self.assertEqual(research.PC_ONLY_FEASIBILITY["status"], research.EXPERIMENTAL)
        text = " ".join(i["detail"] for i in research.PATH_B["items"])
        self.assertIn("26.5", text)
        self.assertIn("RP2350", text)


if __name__ == "__main__":
    unittest.main()
