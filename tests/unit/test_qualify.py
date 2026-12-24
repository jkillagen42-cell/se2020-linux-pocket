import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "launcher"))
sys.path.insert(0, str(ROOT / "tests" / "unit"))

import qualify  # noqa: E402
from test_diag import make_fake_sysfs  # noqa: E402


class QualificationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)
        self.sysfs = make_fake_sysfs(self.root, "12a8", "0000803000009999")

    def test_recovery_instructions_are_comprehensive(self):
        text = qualify.recovery_text()
        self.assertGreaterEqual(len(qualify.RECOVERY_STEPS), 6)
        for phrase in ("Before any experimental step", "Enter DFU", "PC-only trigger fails",
                       "disk-file desktop test", "Recovery after an internal install",
                       "desktop fails", "Path B", "idevicerestore", "27.3.1"):
            self.assertIn(phrase, text, phrase)

    def test_run_qualification_writes_redacted_report(self):
        build = {
            "payload_test": {"ok": True, "output": "test_t8030: ok"},
            "module": {"attempted": True, "ok": True, "output": "built"},
            "module_loaded": False,
        }
        with mock.patch.object(qualify.diag, "build_check", return_value=build):
            result = qualify.run_qualification(
                root=self.root, save=True, run_build=True,
                run_doctor=False, sysfs=str(self.sysfs),
            )
        self.assertTrue(result["ok"])
        self.assertEqual(result["self_test"]["passed"], result["self_test"]["total"])
        self.assertEqual(result["device_mode"], "normal")
        self.assertTrue(result["path"].startswith("logs/qualify-"))
        text_path = self.root / result["path"]
        json_path = self.root / result["json_path"]
        self.assertTrue(text_path.is_file())
        self.assertTrue(json_path.is_file())
        text = text_path.read_text(encoding="utf-8")
        self.assertIn("Wimblton qualification report", text)
        self.assertIn("Recovery instructions", text)
        self.assertIn("What this report does not prove", text)
        self.assertIn("install is gated until these pass", text)
        self.assertIn("Kernel module compile: ok (not loaded)", text)
        # Serial must be redacted everywhere in both saved files.
        for secret in ("0000803000009999",):
            self.assertNotIn(secret, text)
            self.assertNotIn(secret, json_path.read_text(encoding="utf-8"))
        data = json.loads(json_path.read_text(encoding="utf-8"))
        self.assertEqual(data["self_test"]["passed"], data["self_test"]["total"])
        self.assertIn("pwned-dfu", data["gates"]["blockers"])
        self.assertEqual(data["module_loaded"], False)
        self.assertIn("recovery_titles", data)

    def test_failed_build_and_doctor_are_warnings_not_phone_actions(self):
        build = {
            "payload_test": {"ok": True, "output": "ok"},
            "module": {"attempted": False, "ok": False, "output": "headers missing"},
            "module_loaded": False,
        }
        with mock.patch.object(qualify.diag, "build_check", return_value=build):
            result = qualify.run_qualification(
                root=self.root, save=False, run_build=True,
                run_doctor=False, sysfs=str(self.sysfs),
            )
        self.assertTrue(result["ok"])
        self.assertIn("kernel module compile check did not pass", " ".join(result["warnings"]))
        self.assertEqual(result["path"], "")
        self.assertIn("Kernel module compile: not built", result["text"])
        self.assertIn("no phone storage was written", result["text"])

    def test_gate_recording_is_never_performed(self):
        with mock.patch.object(qualify.diag, "build_check", return_value={
            "payload_test": {"ok": True, "output": "ok"},
            "module": {"attempted": False, "ok": False, "output": "skipped"},
            "module_loaded": False,
        }):
            qualify.run_qualification(root=self.root, save=True, run_build=True,
                                      run_doctor=False, sysfs=str(self.sysfs))
        self.assertFalse((self.root / "state" / "results.json").exists())
        self.assertFalse((self.root / "state").exists())


if __name__ == "__main__":
    unittest.main()
