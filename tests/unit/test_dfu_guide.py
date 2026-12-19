import importlib.util
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("dfu_guide", ROOT / "scripts" / "dfu-guide.py")
guide_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(guide_mod)

IDLE = {"volup": "idle", "voldown": "idle", "side": "idle"}


class DfuGuideTests(unittest.TestCase):
    def setUp(self):
        self.fake = {"mode": "normal"}
        self.orig_usb_mode = guide_mod.usb_mode
        guide_mod.usb_mode = lambda: self.fake["mode"]
        self.orig_durations = (guide_mod.PREP_S, guide_mod.PRESS_VOLUMES_S,
                               guide_mod.HOLD_POWER_MAX_S, guide_mod.HOLD_BOTH_IOS_S,
                               guide_mod.KEEP_VOL_IOS_S, guide_mod.HOLD_BOTH_REC_S,
                               guide_mod.KEEP_VOL_REC_S)
        guide_mod.PREP_S = 0.12
        guide_mod.PRESS_VOLUMES_S = 0.12
        guide_mod.HOLD_POWER_MAX_S = 0.6
        guide_mod.HOLD_BOTH_IOS_S = 0.12
        guide_mod.KEEP_VOL_IOS_S = 0.35
        guide_mod.HOLD_BOTH_REC_S = 0.12
        guide_mod.KEEP_VOL_REC_S = 0.35
        self.orig_steps = {
            path: [dict(step) for step in steps] for path, steps in guide_mod.PATHS.items()
        }
        for step in guide_mod.PATHS["ios"]:
            step["seconds"] = {
                "press_volumes": 0.12,
                "hold_power": 0.6,
                "hold_both_ios": 0.12,
                "keep_volume_down": 0.35,
            }[step["id"]]
        for step in guide_mod.PATHS["recovery"]:
            step["seconds"] = 0.12 if step["id"] == "hold_both_rec" else 0.35
        self.addCleanup(self.restore)

    def restore(self):
        guide_mod.usb_mode = self.orig_usb_mode
        (guide_mod.PREP_S, guide_mod.PRESS_VOLUMES_S, guide_mod.HOLD_POWER_MAX_S,
         guide_mod.HOLD_BOTH_IOS_S, guide_mod.KEEP_VOL_IOS_S, guide_mod.HOLD_BOTH_REC_S,
         guide_mod.KEEP_VOL_REC_S) = self.orig_durations
        for path, steps in self.orig_steps.items():
            guide_mod.PATHS[path] = steps

    def wait_phase(self, guide, phase, timeout=2.0):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            snap = guide.snapshot()
            if snap["phase"] == phase:
                return snap
            time.sleep(0.01)
        self.fail(f"phase {phase!r} not reached; last={guide.snapshot()['phase']!r}")

    def test_ios_path_live_usb_advance_and_auto_stop(self):
        guide = guide_mod.Guide()
        snap = self.wait_phase(guide, "ready_ios")
        self.assertTrue(snap["can_start"])
        self.assertEqual(snap["buttons"], IDLE)
        self.assertEqual(snap["lines"][0]["state"], "next")

        guide.start()
        snap = self.wait_phase(guide, "prep")
        self.assertEqual(snap["count_mode"], "timer")
        self.assertGreater(snap["total_ms"], 50)
        self.assertLess(snap["total_ms"], 300)
        self.assertIn("Get ready", snap["action"])
        self.assertEqual(snap["buttons"], IDLE)
        seq = snap["seq"]
        guide.start()
        self.assertEqual(guide.snapshot()["seq"], seq, "START must be ignored during a run")

        snap = self.wait_phase(guide, "press_volumes")
        self.assertEqual(snap["buttons"], {"volup": "press", "voldown": "next", "side": "idle"})
        self.assertIn("Side", snap["next_action"])

        snap = self.wait_phase(guide, "hold_power")
        self.assertEqual(snap["buttons"]["side"], "hold")
        self.assertEqual(snap["count_mode"], "usb")
        self.assertIn("Volume Down", snap["next_action"])

        started = time.monotonic()
        self.fake["mode"] = "none"
        snap = self.wait_phase(guide, "hold_both_ios")
        self.assertLess(time.monotonic() - started, 0.4,
                        "screen-black step must advance on USB change before the 10 s fallback")
        self.assertEqual(snap["buttons"], {"volup": "idle", "voldown": "hold", "side": "hold"})

        snap = self.wait_phase(guide, "keep_volume_down")
        self.assertEqual(snap["buttons"], {"volup": "idle", "voldown": "hold", "side": "release"})
        self.assertIn("DFU", snap["next_action"])

        self.fake["mode"] = "dfu"
        snap = self.wait_phase(guide, "success")
        self.assertIn("DFU mode detected", snap["action"])
        self.assertFalse(snap["can_start"])
        self.assertFalse(snap["can_retry"])
        stopped_seq = snap["seq"]
        time.sleep(0.15)
        self.assertEqual(guide.snapshot()["seq"], stopped_seq, "guide must stop on DFU")

    def test_screen_black_falls_back_to_timer_without_usb_change(self):
        guide = guide_mod.Guide()
        self.wait_phase(guide, "ready_ios")
        guide.start()
        self.wait_phase(guide, "hold_power")
        started = time.monotonic()
        self.wait_phase(guide, "hold_both_ios", timeout=1.5)
        self.assertGreaterEqual(time.monotonic() - started, 0.45)

    def test_recovery_path_and_retry(self):
        self.fake["mode"] = "recovery"
        guide = guide_mod.Guide()
        snap = self.wait_phase(guide, "ready_recovery")
        self.assertTrue(snap["can_start"])
        guide.start()
        snap = self.wait_phase(guide, "hold_both_rec")
        self.assertEqual(snap["buttons"], {"volup": "idle", "voldown": "hold", "side": "hold"})
        snap = self.wait_phase(guide, "keep_volume_down")
        self.assertEqual(snap["buttons"]["side"], "release")
        snap = self.wait_phase(guide, "failed", timeout=1.5)
        self.assertTrue(snap["can_retry"])
        self.assertIn("not detected", snap["action"])

        self.fake["mode"] = "normal"
        guide.retry()
        snap = self.wait_phase(guide, "prep")
        self.assertEqual(snap["path"], "ios")
        self.assertGreater(snap["total_ms"], 50)


if __name__ == "__main__":
    unittest.main()
