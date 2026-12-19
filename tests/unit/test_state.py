import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from launcher import state
from launcher.gates import GateError, install_ready


class StateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)

    def test_empty_state_is_empty(self):
        self.assertEqual(state.load(self.root), {})
        self.assertFalse(install_ready(state.load(self.root)))

    def test_record_and_reload(self):
        state.record("pwned-dfu", "pass", "CPID:8030 PWND:[usbliter8]", self.root)
        loaded = state.load(self.root)
        self.assertEqual(loaded["pwned-dfu"]["status"], "pass")
        self.assertEqual(loaded["pwned-dfu"]["note"], "CPID:8030 PWND:[usbliter8]")
        self.assertIn("recorded_at", loaded["pwned-dfu"])
        self.assertTrue(loaded["pwned-dfu"]["requires_phone"])

    def test_dependency_is_enforced(self):
        with self.assertRaises(GateError):
            state.record("ram-touch", "pass", "", self.root)
        state.record("pwned-dfu", "pass", "", self.root)
        state.record("ram-touch", "pass", "", self.root)
        self.assertEqual(state.load(self.root)["ram-touch"]["status"], "pass")

    def test_install_gate_is_not_unlocked_by_ram_only(self):
        for gate in ("pwned-dfu", "ram-touch", "ram-wifi", "ram-storage"):
            state.record(gate, "pass", "", self.root)
        self.assertFalse(install_ready(state.load(self.root)))
        state.record("disk-desktop", "pass", "", self.root)
        self.assertTrue(install_ready(state.load(self.root)))

    def test_state_is_valid_json_and_has_no_phone_secrets(self):
        state.record("pwned-dfu", "pass", "observed on D79", self.root)
        path = state.state_path(self.root)
        data = json.loads(path.read_text())
        self.assertEqual(data["schema"], 1)
        self.assertIn("iPhone12,8", data["device"])
        self.assertNotIn("serial", path.read_text().lower())
        self.assertNotIn("ecid", path.read_text().lower())

    def test_bad_json_is_reported(self):
        path = state.state_path(self.root)
        path.parent.mkdir(parents=True)
        path.write_text("{not json")
        with self.assertRaises(state.StateError):
            state.load(self.root)


if __name__ == "__main__":
    unittest.main()
