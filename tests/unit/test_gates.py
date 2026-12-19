import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from launcher import gates


class GateTests(unittest.TestCase):
    def test_empty_install_is_blocked(self):
        self.assertFalse(gates.install_ready({}))
        self.assertEqual(
            gates.install_blockers({}),
            ("pwned-dfu", "ram-touch", "ram-wifi", "ram-storage", "disk-desktop"),
        )

    def test_install_gate_order(self):
        results = {
            "pwned-dfu": {"status": "pass"},
            "ram-touch": {"status": "pass"},
            "ram-wifi": {"status": "pass"},
            "ram-storage": {"status": "pass"},
            "disk-desktop": {"status": "pass"},
        }
        self.assertTrue(gates.install_ready(results))
        self.assertEqual(gates.install_blockers(results), ())
        self.assertEqual(gates.next_gate(results), "internal-install")

    def test_pass_requires_prerequisites(self):
        results = {"pwned-dfu": {"status": "pass"}}
        ok, reason = gates.can_record(results, "ram-touch", "pass")
        self.assertTrue(ok, reason)
        ok, reason = gates.can_record(results, "disk-desktop", "pass")
        self.assertFalse(ok)
        self.assertIn("ram-touch", reason)

    def test_failure_is_always_recordable(self):
        ok, reason = gates.can_record({}, "disk-desktop", "fail")
        self.assertTrue(ok, reason)

    def test_unknown_gate_is_rejected(self):
        with self.assertRaises(gates.GateError):
            gates.result_status({}, "not-a-gate")
        ok, _ = gates.can_record({}, "not-a-gate", "pass")
        self.assertFalse(ok)

    def test_status_labels_do_not_claim_completion(self):
        rows = gates.status_rows({})
        labels = {row["name"]: row["label"] for row in rows}
        self.assertEqual(labels["pwned-dfu"], "PHONE TEST REQUIRED")
        self.assertIn("PHONE TEST REQUIRED", labels["disk-desktop"])
        self.assertEqual(labels["internal-install"], "GATED — PHONE TEST REQUIRED")


if __name__ == "__main__":
    unittest.main()
