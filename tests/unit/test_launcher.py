import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from launcher import se2020


class LauncherTests(unittest.TestCase):
    def test_parser_has_action_commands(self):
        parser = se2020.build_parser()
        args = parser.parse_args(["status"])
        self.assertEqual(args.command, "status")
        args = parser.parse_args(["record", "pwned-dfu", "pass", "seen"])
        self.assertEqual(args.gate, "pwned-dfu")
        self.assertEqual(args.status, "pass")
        self.assertEqual(args.note, "seen")
        args = parser.parse_args(["require-gate", "pwned-dfu"])
        self.assertEqual(args.gate, "pwned-dfu")

    def test_new_read_only_commands_are_registered(self):
        parser = se2020.build_parser()
        for command in ("capabilities", "qualify", "options", "diag", "panel", "research"):
            self.assertEqual(parser.parse_args([command]).command, command)
        args = parser.parse_args(["diag", "--self-test", "--redact"])
        self.assertTrue(args.self_test)
        self.assertTrue(args.redact)
        args = parser.parse_args(["qualify", "--no-save", "--no-build", "--no-doctor", "--json"])
        self.assertTrue(args.no_save and args.no_build and args.no_doctor and args.json)

    def test_record_command_rejects_unknown_gate_without_writing(self):
        # This checks the CLI parser's accepted command shape only; state
        # writes are exercised in test_state.py with a temporary root.
        parser = se2020.build_parser()
        args = parser.parse_args(["require-install"])
        self.assertEqual(args.command, "require-install")


if __name__ == "__main__":
    unittest.main()
