import os
import struct
import sys
import unittest

sys.path.insert(
    0,
    os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "py_modules"),
)

from sleep_timer_core import (
    EV_KEY,
    INPUT_EVENT_STRUCT,
    PRESET_MINUTES,
    SleepTimerEngine,
    format_key_label,
    format_preset_label,
    is_capture_key_code,
    parse_input_events,
)


class FakeClock:
    def __init__(self, start: float = 1000.0) -> None:
        self.mono = start
        self.boot = start

    def advance(self, seconds: float) -> None:
        self.mono += seconds
        self.boot += seconds

    def simulate_suspend(self, sleep_seconds: float) -> None:
        self.boot += sleep_seconds


class SleepTimerCoreTests(unittest.TestCase):
    def test_cycle_sequence_matches_requested_presets(self) -> None:
        clock = FakeClock()
        engine = SleepTimerEngine(mono_fn=lambda: clock.mono, boot_fn=lambda: clock.boot)

        expected = [30, 60, 120, 180, 240, 0, 30]
        actual = []
        for _ in expected:
            snap = engine.cycle_preset()
            actual.append(snap["preset_minutes"])
            self.assertEqual(snap["overlay_mode"], "selection")
            self.assertTrue(snap["overlay_visible"])
        self.assertEqual(actual, expected)
        self.assertEqual(PRESET_MINUTES, (0, 30, 60, 120, 180, 240))

    def test_selection_overlay_auto_hides(self) -> None:
        clock = FakeClock()
        engine = SleepTimerEngine(
            mono_fn=lambda: clock.mono,
            boot_fn=lambda: clock.boot,
            selection_display_sec=4.0,
        )
        engine.set_preset(60, show_overlay=True)
        self.assertEqual(engine.tick().state["overlay_mode"], "selection")

        clock.advance(3.5)
        self.assertEqual(engine.tick().state["overlay_mode"], "selection")

        clock.advance(1.0)
        res = engine.tick()
        self.assertEqual(res.state["overlay_mode"], "hidden")
        self.assertFalse(res.state["overlay_visible"])
        self.assertTrue(res.state["active"])

    def test_five_minute_warning_and_one_minute_countdown_to_sleep(self) -> None:
        clock = FakeClock()
        engine = SleepTimerEngine(
            mono_fn=lambda: clock.mono,
            boot_fn=lambda: clock.boot,
            selection_display_sec=4.0,
            warning_display_sec=8.0,
        )
        engine.set_preset(30, show_overlay=True)
        clock.advance(5.0)
        self.assertEqual(engine.tick().state["overlay_mode"], "hidden")

        clock.advance(24 * 60 + 55)
        res_warn = engine.tick()
        self.assertEqual(res_warn.state["overlay_mode"], "warning")
        self.assertEqual(res_warn.state["remaining_seconds"], 300)
        self.assertFalse(res_warn.should_sleep)

        clock.advance(8.5)
        res_after_warn = engine.tick()
        self.assertEqual(res_after_warn.state["overlay_mode"], "hidden")

        clock.advance(3 * 60 + 51.5)
        res_cd = engine.tick()
        self.assertEqual(res_cd.state["overlay_mode"], "countdown")
        self.assertEqual(res_cd.state["remaining_seconds"], 60)
        self.assertFalse(res_cd.should_sleep)

        clock.advance(45.0)
        res_cd2 = engine.tick()
        self.assertEqual(res_cd2.state["overlay_mode"], "countdown")
        self.assertEqual(res_cd2.state["remaining_seconds"], 15)

        clock.advance(15.0)
        res_sleep = engine.tick()
        self.assertTrue(res_sleep.should_sleep)
        self.assertEqual(res_sleep.state["overlay_mode"], "sleeping")
        self.assertFalse(res_sleep.state["active"])
        self.assertEqual(res_sleep.state["preset_minutes"], 0)

        clock.advance(1.0)
        res_no_double = engine.tick()
        self.assertFalse(res_no_double.should_sleep)

    def test_cycle_during_final_minute_cancels_impending_sleep(self) -> None:
        clock = FakeClock()
        engine = SleepTimerEngine(mono_fn=lambda: clock.mono, boot_fn=lambda: clock.boot)
        engine.set_preset(240, show_overlay=True)
        clock.advance(239 * 60 + 30)
        self.assertEqual(engine.tick().state["overlay_mode"], "countdown")

        snap = engine.cycle_preset()
        self.assertEqual(snap["preset_minutes"], 0)
        self.assertFalse(snap["active"])
        self.assertEqual(snap["overlay_mode"], "selection")

        clock.advance(60.0)
        res = engine.tick()
        self.assertFalse(res.should_sleep)
        self.assertEqual(res.state["overlay_mode"], "hidden")

    def test_wake_from_sleep_resets_active_timer(self) -> None:
        clock = FakeClock()
        engine = SleepTimerEngine(mono_fn=lambda: clock.mono, boot_fn=lambda: clock.boot)
        engine.set_preset(60, show_overlay=False)
        clock.advance(10.0)
        clock.simulate_suspend(3600.0)

        res = engine.tick()
        self.assertFalse(res.should_sleep)
        self.assertFalse(res.state["active"])
        self.assertEqual(res.state["preset_minutes"], 0)
        self.assertEqual(res.state["overlay_mode"], "hidden")

    def test_preview_never_sleeps(self) -> None:
        clock = FakeClock()
        engine = SleepTimerEngine(mono_fn=lambda: clock.mono, boot_fn=lambda: clock.boot)
        snap = engine.start_preview("countdown")
        self.assertTrue(snap["preview"])
        self.assertEqual(snap["overlay_mode"], "countdown")

        clock.advance(20.0)
        res = engine.tick()
        self.assertFalse(res.should_sleep)
        self.assertFalse(res.state["preview"])
        self.assertEqual(res.state["overlay_mode"], "hidden")

    def test_parse_input_events_and_labels(self) -> None:
        raw = b"".join(
            [
                INPUT_EVENT_STRUCT.pack(100, 1, EV_KEY, 68, 1),
                INPUT_EVENT_STRUCT.pack(100, 2, EV_KEY, 68, 0),
                b"\x00\x01\x02",
            ]
        )
        parsed = parse_input_events(raw)
        self.assertEqual(parsed, [(EV_KEY, 68, 1), (EV_KEY, 68, 0)])
        self.assertFalse(is_capture_key_code(116))
        self.assertFalse(is_capture_key_code(0x130))
        self.assertTrue(is_capture_key_code(68))
        self.assertEqual(format_key_label("KEY_F10"), "F10")
        self.assertEqual(format_key_label("KEY_SCROLLLOCK"), "Scroll Lock")
        self.assertEqual(format_preset_label(0), "Off")
        self.assertEqual(format_preset_label(30), "30 min")
        self.assertEqual(format_preset_label(120), "2 hr")


if __name__ == "__main__":
    unittest.main()
