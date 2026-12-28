from dataclasses import dataclass
import struct
import time
from typing import Callable, Optional

PRESET_MINUTES = (0, 30, 60, 120, 180, 240)

INPUT_EVENT_STRUCT = struct.Struct("llHHI")
EV_KEY = 1

KEY_NAMES: dict[int, str] = {
    1: "KEY_ESC",
    2: "KEY_1",
    3: "KEY_2",
    4: "KEY_3",
    5: "KEY_4",
    6: "KEY_5",
    7: "KEY_6",
    8: "KEY_7",
    9: "KEY_8",
    10: "KEY_9",
    11: "KEY_0",
    12: "KEY_MINUS",
    13: "KEY_EQUAL",
    14: "KEY_BACKSPACE",
    15: "KEY_TAB",
    16: "KEY_Q",
    17: "KEY_W",
    18: "KEY_E",
    19: "KEY_R",
    20: "KEY_T",
    21: "KEY_Y",
    22: "KEY_U",
    23: "KEY_I",
    24: "KEY_O",
    25: "KEY_P",
    28: "KEY_ENTER",
    30: "KEY_A",
    31: "KEY_S",
    32: "KEY_D",
    33: "KEY_F",
    34: "KEY_G",
    35: "KEY_H",
    36: "KEY_J",
    37: "KEY_K",
    38: "KEY_L",
    44: "KEY_Z",
    45: "KEY_X",
    46: "KEY_C",
    47: "KEY_V",
    48: "KEY_B",
    49: "KEY_N",
    50: "KEY_M",
    57: "KEY_SPACE",
    59: "KEY_F1",
    60: "KEY_F2",
    61: "KEY_F3",
    62: "KEY_F4",
    63: "KEY_F5",
    64: "KEY_F6",
    65: "KEY_F7",
    66: "KEY_F8",
    67: "KEY_F9",
    68: "KEY_F10",
    70: "KEY_SCROLLLOCK",
    87: "KEY_F11",
    88: "KEY_F12",
    99: "KEY_SYSRQ",
    102: "KEY_HOME",
    104: "KEY_PAGEUP",
    107: "KEY_END",
    109: "KEY_PAGEDOWN",
    110: "KEY_INSERT",
    111: "KEY_DELETE",
    113: "KEY_MUTE",
    114: "KEY_VOLUMEDOWN",
    115: "KEY_VOLUMEUP",
    116: "KEY_POWER",
    119: "KEY_PAUSE",
    127: "KEY_COMPOSE",
    128: "KEY_STOP",
    139: "KEY_MENU",
    142: "KEY_SLEEP",
    150: "KEY_WWW",
    152: "KEY_SCREENLOCK",
    155: "KEY_MAIL",
    156: "KEY_BOOKMARKS",
    158: "KEY_BACK",
    159: "KEY_FORWARD",
    163: "KEY_NEXTSONG",
    164: "KEY_PLAYPAUSE",
    165: "KEY_PREVIOUSSONG",
    166: "KEY_STOPCD",
    167: "KEY_RECORD",
    168: "KEY_REWIND",
    172: "KEY_HOMEPAGE",
    183: "KEY_F13",
    184: "KEY_F14",
    185: "KEY_F15",
    186: "KEY_F16",
    187: "KEY_F17",
    188: "KEY_F18",
    189: "KEY_F19",
    190: "KEY_F20",
    191: "KEY_F21",
    192: "KEY_F22",
    193: "KEY_F23",
    194: "KEY_F24",
    207: "KEY_PLAY",
    208: "KEY_FASTFORWARD",
    358: "KEY_INFO",
    362: "KEY_PROGRAM",
    365: "KEY_EPG",
    370: "KEY_SUBTITLE",
    372: "KEY_ZOOM",
    375: "KEY_ASPECT_RATIO",
    377: "KEY_TV",
    392: "KEY_AUDIO",
    398: "KEY_RED",
    399: "KEY_GREEN",
    400: "KEY_YELLOW",
    401: "KEY_BLUE",
    402: "KEY_CHANNELUP",
    403: "KEY_CHANNELDOWN",
    581: "KEY_SCREENSAVER",
}

PRESET_KEY_OPTIONS = (
    {"code": 67, "name": "KEY_F9", "label": "F9 (Recommended)"},
    {"code": 68, "name": "KEY_F10", "label": "F10 (Recommended)"},
    {"code": 119, "name": "KEY_PAUSE", "label": "Pause / Break"},
    {"code": 70, "name": "KEY_SCROLLLOCK", "label": "Scroll Lock"},
    {"code": 183, "name": "KEY_F13", "label": "F13"},
    {"code": 184, "name": "KEY_F14", "label": "F14"},
    {"code": 185, "name": "KEY_F15", "label": "F15"},
    {"code": 186, "name": "KEY_F16", "label": "F16"},
    {"code": 192, "name": "KEY_F22", "label": "F22"},
    {"code": 358, "name": "KEY_INFO", "label": "Info"},
    {"code": 370, "name": "KEY_SUBTITLE", "label": "Subtitle"},
    {"code": 398, "name": "KEY_RED", "label": "Red"},
    {"code": 399, "name": "KEY_GREEN", "label": "Green"},
    {"code": 400, "name": "KEY_YELLOW", "label": "Yellow"},
    {"code": 401, "name": "KEY_BLUE", "label": "Blue"},
    {"code": 156, "name": "KEY_BOOKMARKS", "label": "Bookmarks"},
    {"code": 581, "name": "KEY_SCREENSAVER", "label": "Screensaver"},
)

BLOCKED_CAPTURE_CODES = frozenset({116})

KEY_WARNINGS: dict[int, str] = {
    142: "KEY_SLEEP triggers systemd-logind suspend immediately unless HandleSuspendKey=ignore is set.",
    193: "KEY_F23 is used by sofabaton-home.py for Steam Menu / Quick Access.",
    194: "KEY_F24 is used by sofabaton-home.py for Steam Home.",
    88: "KEY_F12 is Steam's default screenshot key.",
}


def key_code_to_name(code: int) -> str:
    if code in KEY_NAMES:
        return KEY_NAMES[code]
    try:
        from evdev import ecodes

        raw = ecodes.KEY.get(code)
        if isinstance(raw, list) and raw:
            return str(raw[0])
        if isinstance(raw, str):
            return raw
    except Exception:
        pass
    return f"KEY_{code}"


def format_key_label(name: str) -> str:
    clean = name.upper()
    if clean.startswith("KEY_"):
        clean = clean[4:]
    overrides = {
        "SCROLLLOCK": "Scroll Lock",
        "PAUSE": "Pause",
        "SYSRQ": "Print Screen",
        "PLAYPAUSE": "Play/Pause",
        "NEXTSONG": "Next Track",
        "PREVIOUSSONG": "Prev Track",
        "VOLUMEDOWN": "Volume Down",
        "VOLUMEUP": "Volume Up",
        "SCREENLOCK": "Screen Lock",
        "SCREENSAVER": "Screensaver",
        "ASPECT_RATIO": "Aspect Ratio",
        "FASTFORWARD": "Fast Forward",
        "CHANNELUP": "Channel Up",
        "CHANNELDOWN": "Channel Down",
        "PAGEUP": "Page Up",
        "PAGEDOWN": "Page Down",
        "HOMEPAGE": "Homepage",
    }
    if clean in overrides:
        return overrides[clean]
    if clean.startswith("F") and clean[1:].isdigit():
        return clean
    return clean.replace("_", " ").title()


def format_preset_label(minutes: int) -> str:
    if minutes <= 0:
        return "Off"
    if minutes < 60:
        return f"{minutes} min"
    hours, rem = divmod(minutes, 60)
    if rem == 0:
        return f"{hours} hr"
    return f"{hours}h {rem}m"


def parse_input_events(data: bytes) -> list[tuple[int, int, int]]:
    events: list[tuple[int, int, int]] = []
    size = INPUT_EVENT_STRUCT.size
    count = len(data) // size
    for i in range(count):
        _, _, ev_type, code, value = INPUT_EVENT_STRUCT.unpack_from(data, i * size)
        events.append((ev_type, code, value))
    return events


def is_capture_key_code(code: int) -> bool:
    if code in BLOCKED_CAPTURE_CODES:
        return False
    if 0x100 <= code <= 0x15F:
        return False
    return code > 0


def default_boot_clock() -> float:
    if hasattr(time, "CLOCK_BOOTTIME"):
        return time.clock_gettime(time.CLOCK_BOOTTIME)
    return time.monotonic()


@dataclass
class TickResult:
    changed: bool
    should_sleep: bool
    state: dict


class SleepTimerEngine:
    def __init__(
        self,
        mono_fn: Callable[[], float] = time.monotonic,
        boot_fn: Callable[[], float] = default_boot_clock,
        selection_display_sec: float = 4.0,
        warning_display_sec: float = 8.0,
        warning_threshold_sec: int = 300,
        countdown_threshold_sec: int = 60,
        sleep_mode_label: str = "hibernate",
    ) -> None:
        self._mono = mono_fn
        self._boot = boot_fn
        self.selection_display_sec = selection_display_sec
        self.warning_display_sec = warning_display_sec
        self.warning_threshold_sec = warning_threshold_sec
        self.countdown_threshold_sec = countdown_threshold_sec
        self.sleep_mode_label = sleep_mode_label

        now = self._mono()
        self._last_mono = now
        self._last_boot = self._boot()

        self.active = False
        self.preset_minutes = 0
        self.end_mono: Optional[float] = None
        self.warned_5m = False
        self.sleep_triggered = False

        self.overlay_mode = "hidden"
        self.overlay_until: Optional[float] = None
        self.overlay_seq = 0

        self.preview_mode: Optional[str] = None
        self.preview_end_mono: Optional[float] = None
        self.preview_until: Optional[float] = None
        self.preview_preset_minutes = 60

        self._last_snapshot_key: Optional[tuple] = None

    def set_display_durations(
        self, selection_display_sec: float, warning_display_sec: float
    ) -> None:
        self.selection_display_sec = max(2.0, min(15.0, float(selection_display_sec)))
        self.warning_display_sec = max(3.0, min(30.0, float(warning_display_sec)))

    def clear_preview(self) -> None:
        self.preview_mode = None
        self.preview_end_mono = None
        self.preview_until = None

    def set_preset(self, minutes: int, show_overlay: bool = True) -> dict:
        self.clear_preview()
        now = self._mono()
        self._sync_clocks(now)
        minutes = max(0, int(minutes))
        self.sleep_triggered = False

        if minutes == 0:
            self.active = False
            self.preset_minutes = 0
            self.end_mono = None
            self.warned_5m = False
        else:
            self.active = True
            self.preset_minutes = minutes
            total_sec = minutes * 60.0
            self.end_mono = now + total_sec
            self.warned_5m = total_sec <= self.warning_threshold_sec

        if show_overlay:
            self.overlay_mode = "selection"
            self.overlay_until = now + self.selection_display_sec
            self.overlay_seq += 1
        else:
            self.overlay_mode = "hidden"
            self.overlay_until = None

        return self.snapshot(now)

    def cycle_preset(self) -> dict:
        if not self.active:
            return self.set_preset(PRESET_MINUTES[1], show_overlay=True)
        try:
            idx = PRESET_MINUTES.index(self.preset_minutes)
            next_minutes = PRESET_MINUTES[(idx + 1) % len(PRESET_MINUTES)]
        except ValueError:
            next_minutes = 0
            for candidate in PRESET_MINUTES[1:]:
                if candidate > self.preset_minutes:
                    next_minutes = candidate
                    break
        return self.set_preset(next_minutes, show_overlay=True)

    def add_minutes(self, delta: int) -> dict:
        self.clear_preview()
        now = self._mono()
        self._sync_clocks(now)
        delta_sec = int(delta) * 60.0
        if not self.active or self.end_mono is None:
            if delta > 0:
                return self.set_preset(delta, show_overlay=True)
            return self.snapshot(now)

        new_remaining = max(0.0, (self.end_mono - now) + delta_sec)
        if new_remaining <= 0:
            return self.set_preset(0, show_overlay=True)

        self.end_mono = now + new_remaining
        self.preset_minutes = max(1, int(round(new_remaining / 60.0)))
        if new_remaining > self.warning_threshold_sec:
            self.warned_5m = False
        self.sleep_triggered = False
        self.overlay_mode = "selection"
        self.overlay_until = now + self.selection_display_sec
        self.overlay_seq += 1
        return self.snapshot(now)

    def start_preview(self, mode: str) -> dict:
        now = self._mono()
        self._sync_clocks(now)
        self.overlay_seq += 1
        if mode == "selection":
            self.preview_mode = "selection"
            self.preview_preset_minutes = self.preset_minutes if self.active else 120
            self.preview_end_mono = now + self.preview_preset_minutes * 60.0
            self.preview_until = now + self.selection_display_sec
        elif mode == "warning":
            self.preview_mode = "warning"
            self.preview_preset_minutes = 60
            self.preview_end_mono = now + 300.0
            self.preview_until = now + self.warning_display_sec
        elif mode == "countdown":
            self.preview_mode = "countdown"
            self.preview_preset_minutes = 60
            self.preview_end_mono = now + 15.0
            self.preview_until = now + 15.0
        else:
            self.clear_preview()
        return self.snapshot(now)

    def _sync_clocks(self, now: float) -> bool:
        boot = self._boot()
        mono_delta = now - self._last_mono
        boot_delta = boot - self._last_boot
        self._last_mono = now
        self._last_boot = boot
        return (boot_delta - mono_delta) > 5.0

    def reset_after_wake(self) -> None:
        self.clear_preview()
        self.active = False
        self.preset_minutes = 0
        self.end_mono = None
        self.warned_5m = False
        self.sleep_triggered = False
        self.overlay_mode = "hidden"
        self.overlay_until = None

    def tick(self) -> TickResult:
        now = self._mono()
        woke_from_sleep = self._sync_clocks(now)
        should_sleep = False

        if woke_from_sleep and (self.active or self.sleep_triggered):
            self.reset_after_wake()

        if self.preview_mode is not None:
            if self.preview_until is not None and now >= self.preview_until:
                self.clear_preview()
        elif self.active and self.end_mono is not None:
            remaining = max(0.0, self.end_mono - now)
            if remaining <= 0.0 and not self.sleep_triggered:
                self.sleep_triggered = True
                self.active = False
                self.preset_minutes = 0
                self.end_mono = None
                self.warned_5m = False
                self.overlay_mode = "sleeping"
                self.overlay_until = now + 5.0
                self.overlay_seq += 1
                should_sleep = True
            else:
                selection_active = (
                    self.overlay_mode == "selection"
                    and self.overlay_until is not None
                    and now < self.overlay_until
                )
                if remaining <= self.countdown_threshold_sec:
                    if not selection_active and self.overlay_mode != "countdown":
                        self.overlay_mode = "countdown"
                        self.overlay_until = None
                        self.overlay_seq += 1
                elif remaining <= self.warning_threshold_sec and not self.warned_5m:
                    self.warned_5m = True
                    if not selection_active:
                        self.overlay_mode = "warning"
                        self.overlay_until = now + self.warning_display_sec
                        self.overlay_seq += 1
                elif self.overlay_until is not None and now >= self.overlay_until:
                    self.overlay_mode = "hidden"
                    self.overlay_until = None
        else:
            if self.overlay_until is not None and now >= self.overlay_until:
                self.overlay_mode = "hidden"
                self.overlay_until = None
                self.sleep_triggered = False

        state = self.snapshot(now)
        snap_key = (
            state["active"],
            state["preset_minutes"],
            state["remaining_seconds"],
            state["overlay_mode"],
            state["overlay_visible"],
            state["overlay_seq"],
            state["preview"],
            state["sleep_mode_label"],
        )
        changed = snap_key != self._last_snapshot_key
        self._last_snapshot_key = snap_key
        return TickResult(changed=changed, should_sleep=should_sleep, state=state)

    def snapshot(self, now: Optional[float] = None) -> dict:
        if now is None:
            now = self._mono()

        if self.preview_mode is not None:
            rem_f = (
                max(0.0, self.preview_end_mono - now)
                if self.preview_end_mono is not None
                else 0.0
            )
            rem_sec = int(rem_f + 0.999) if rem_f > 0 else 0
            return {
                "active": self.active,
                "preset_minutes": self.preview_preset_minutes,
                "preset_label": format_preset_label(self.preview_preset_minutes),
                "remaining_seconds": rem_sec,
                "countdown_total_seconds": 15
                if self.preview_mode == "countdown"
                else self.countdown_threshold_sec,
                "overlay_mode": self.preview_mode,
                "overlay_visible": True,
                "overlay_seq": self.overlay_seq,
                "preview": True,
                "sleep_mode_label": self.sleep_mode_label,
                "presets": list(PRESET_MINUTES),
            }

        rem_f = (
            max(0.0, self.end_mono - now)
            if (self.active and self.end_mono is not None)
            else 0.0
        )
        rem_sec = int(rem_f + 0.999) if rem_f > 0 else 0
        return {
            "active": self.active,
            "preset_minutes": self.preset_minutes,
            "preset_label": format_preset_label(self.preset_minutes),
            "remaining_seconds": rem_sec,
            "countdown_total_seconds": self.countdown_threshold_sec,
            "overlay_mode": self.overlay_mode,
            "overlay_visible": self.overlay_mode != "hidden",
            "overlay_seq": self.overlay_seq,
            "preview": False,
            "sleep_mode_label": self.sleep_mode_label,
            "presets": list(PRESET_MINUTES),
        }
