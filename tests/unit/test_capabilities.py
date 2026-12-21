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

import capabilities  # noqa: E402
import panel  # noqa: E402
from test_diag import make_fake_sysfs  # noqa: E402


class CapabilityTests(unittest.TestCase):
    def test_only_leave_ios_is_physically_verified(self):
        verified = capabilities.verified()
        self.assertEqual([item["id"] for item in verified], ["leave-ios-untouched"])
        self.assertEqual(verified[0]["status"], capabilities.VERIFIED)
        self.assertEqual(verified[0]["scope"], capabilities.PHYSICAL_VERIFICATION)

    def test_no_experimental_item_is_marked_verified(self):
        for item in capabilities.CAPABILITIES:
            if item["status"] == capabilities.VERIFIED:
                continue
            self.assertNotEqual(item["scope"], capabilities.PHYSICAL_VERIFICATION, item["id"])
            self.assertNotIn(item["id"], [v["id"] for v in capabilities.verified()])

    def test_every_item_has_a_required_label_and_limit(self):
        allowed = {
            capabilities.VERIFIED, capabilities.HOST_DEV_COMPLETE,
            capabilities.EXPERIMENTAL, capabilities.AWAITING_PHONE,
            capabilities.HARDWARE_REQUIRED, capabilities.UNAVAILABLE,
        }
        for item in capabilities.CAPABILITIES:
            self.assertIn(item["status"], allowed, item["id"])
            self.assertTrue(item["detail"])
            self.assertTrue(item["limits"])

    def test_groups_cover_all_capabilities(self):
        groups = capabilities.grouped()
        total = sum(len(items) for items in groups.values())
        self.assertEqual(total, len(capabilities.CAPABILITIES))
        self.assertTrue(groups["experimental"])
        self.assertTrue(groups["awaiting_phone"])
        self.assertTrue(groups["host_dev"])
        # The PC-only trigger must never be listed as verified.
        self.assertIn("pc-only-xhci-trigger", [i["id"] for i in groups["experimental"]])
        self.assertNotIn("pc-only-xhci-trigger", [i["id"] for i in groups["verified"]])

    def test_summary_text_separates_verified_and_experimental(self):
        text = capabilities.summary_text()
        self.assertIn("Physically verified", text)
        self.assertIn("Experimental (not proven on hardware)", text)
        self.assertIn("REQUIRES RP2350 HARDWARE", text)
        self.assertIn("Leave the installed iOS 26.5 untouched", text)

    def test_liter8_result_is_not_claimed_by_this_project(self):
        item = next(i for i in capabilities.CAPABILITIES if i["id"] == "liter8-custom-ios")
        self.assertEqual(item["status"], capabilities.HARDWARE_REQUIRED)
        self.assertIn("Not produced, installed or tested by this project", item["limits"])
        self.assertIn("RP2350", item["limits"])

    def test_panel_state_exposes_capability_split(self):
        with tempfile.TemporaryDirectory() as tmp:
            sysfs = make_fake_sysfs(Path(tmp), "12a8", "0000803000000001")
            with mock.patch.dict(os.environ, {"SE2020_SYSFS": str(sysfs)}):
                state = panel.build_state()
        self.assertEqual(state["capabilities"]["verified_count"], 1)
        self.assertEqual(state["capabilities"]["total_count"], len(capabilities.CAPABILITIES))
        blob = json.dumps(state)
        self.assertNotIn("0000803000000001", blob)


if __name__ == "__main__":
    unittest.main()
