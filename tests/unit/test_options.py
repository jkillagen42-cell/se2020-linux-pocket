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
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests" / "unit"))

import diag  # noqa: E402
import options  # noqa: E402
import panel  # noqa: E402
from test_diag import make_fake_sysfs  # noqa: E402


class OptionsTests(unittest.TestCase):
    def test_ranking_puts_working_ios_first(self):
        ranked = options.rank()
        self.assertEqual(ranked[0]["id"], "ios-current")
        self.assertEqual(ranked[0]["status"], options.VERIFIED)
        ids = [item["id"] for item in ranked]
        self.assertLess(ids.index("ios-current"), ids.index("ios-signed"))
        self.assertLess(ids.index("ios-signed"), ids.index("orchard-minimal-alpine"))
        self.assertLess(ids.index("orchard-minimal-alpine"), ids.index("orchard-omarchy-a"))

    def test_unavailable_options_score_zero_and_are_last(self):
        ranked = options.rank()
        tail = ranked[-4:]
        self.assertTrue(all(item["status"] == options.UNAVAILABLE for item in tail))
        for item in tail:
            self.assertEqual(item["score"], 0.0)

    def test_no_alternative_claims_verified_d79_boot(self):
        for item in options.CANDIDATES:
            if item["kind"] == "iOS":
                continue
            self.assertIn(item["status"], {
                options.EXPERIMENTAL, options.UNAVAILABLE, options.HARDWARE_REQUIRED,
            })
            self.assertNotEqual(item["scores"]["standalone"], 5)
        text = " ".join(item["limits"] for item in options.CANDIDATES)
        self.assertIn("Never booted on D79", text)

    def test_lightweight_analysis_is_present(self):
        analysis = options.lightweight_analysis()
        self.assertIn("Minimal Alpine", analysis["conclusion"])
        self.assertGreaterEqual(len(analysis["points"]), 3)

    def test_summary_text_mentions_recommendation(self):
        text = options.summary_text()
        self.assertIn("Most reliable candidate", text)
        self.assertIn("iOS 26.5", text)

    def test_liter8_is_hardware_required_and_not_claimed_here(self):
        item = next(i for i in options.CANDIDATES if i["id"] == "liter8-custom-ios")
        self.assertEqual(item["status"], options.HARDWARE_REQUIRED)
        self.assertIn("RP2350", item["requires"])
        self.assertIn("Not produced or tested by this project", item["limits"])
        self.assertIn("Liter8", options.summary_text())

    def test_panel_exposes_os_section(self):
        with tempfile.TemporaryDirectory() as tmp:
            sysfs = make_fake_sysfs(Path(tmp), "12a8", "0000803000000001")
            with mock.patch.dict(os.environ, {"SE2020_SYSFS": str(sysfs)}):
                state = panel.build_state()
        ranked = state["research"]["options"]["ranked"]
        self.assertEqual(ranked[0]["id"], "ios-current")
        self.assertIn("sec-os", panel.PAGE)
        self.assertIn("OS Selection Panel", panel.PAGE)


class IosInfoTests(unittest.TestCase):
    def test_restricted_to_normal_mode(self):
        info = diag.query_ios_info({"present": True, "mode": "dfu"})
        self.assertFalse(info["available"])
        self.assertEqual(info["fields"], {})

    def test_whitelisted_fields_only_and_no_secrets(self):
        sample = (
            "DeviceName: Test iPhone\n"
            "ProductType: iPhone12,8\n"
            "ProductVersion: 26.5\n"
            "BuildVersion: 23F77\n"
            "HardwareModel: D79AP\n"
            "CPUArchitecture: arm64e\n"
            "SerialNumber: SECRETSERIAL\n"
            "UniqueDeviceID: SECRETUDID\n"
            "UniqueChipID: 123456789\n"
        )

        class Proc:
            returncode = 0
            stdout = sample
            stderr = ""

        with mock.patch.object(diag, "_which", return_value=True):
            info = diag.query_ios_info(
                {"present": True, "mode": "normal"},
                runner=lambda *a, **k: Proc(),
            )
        self.assertTrue(info["available"])
        self.assertEqual(info["fields"]["ProductType"], "iPhone12,8")
        self.assertEqual(info["fields"]["ProductVersion"], "26.5")
        blob = json.dumps(info)
        for secret in ("SECRETSERIAL", "SECRETUDID", "123456789", "SerialNumber", "UniqueDeviceID"):
            self.assertNotIn(secret, blob)

    def test_tool_failure_is_reported_not_raised(self):
        with mock.patch.object(diag, "_which", return_value=True):
            def boom(*a, **k):
                raise OSError("timed out")
            info = diag.query_ios_info({"present": True, "mode": "normal"}, runner=boom)
        self.assertFalse(info["available"])
        self.assertIn("timed out", info["reason"])


if __name__ == "__main__":
    unittest.main()
