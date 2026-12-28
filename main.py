import asyncio
from dataclasses import dataclass
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from typing import Optional

_PY_MODULES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "py_modules")
if _PY_MODULES not in sys.path:
    sys.path.insert(0, _PY_MODULES)

import decky
from sleep_timer_core import (
    EV_KEY,
    KEY_WARNINGS,
    PRESET_KEY_OPTIONS,
    PRESET_MINUTES,
    SleepTimerEngine,
    format_key_label,
    is_capture_key_code,
    key_code_to_name,
    parse_input_events,
)

BC250_SLEEP_MODE_FILE = "/etc/bc250-sleep/mode"
DEFAULT_SETTINGS = {
    "bound_key_code": None,
    "bound_key_name": "",
    "bound_device_name": "",
    "bound_device_uniq": "",
    "match_only_bound_device": True,
    "selection_display_sec": 4.0,
    "warning_display_sec": 8.0,
}


def _clean_env() -> dict[str, str]:
    env = dict(os.environ)
    orig = env.pop("LD_LIBRARY_PATH_ORIG", None)
    if orig:
        env["LD_LIBRARY_PATH"] = orig
    else:
        env.pop("LD_LIBRARY_PATH", None)
    return env


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return ""


def _read_bc250_sleep_mode() -> str:
    raw = _read_text(Path(BC250_SLEEP_MODE_FILE)).lower()
    if raw in ("hibernate", "s3"):
        return raw
    return "suspend"


def _has_keyboard_keys(key_caps_hex: str) -> bool:
    if not key_caps_hex:
        return False
    parts = key_caps_hex.split()
    return any(int(p, 16) != 0 for p in parts)


@dataclass
class OpenInputDevice:
    path: str
    fd: int
    name: str
    uniq: str


class Plugin:
    def __init__(self) -> None:
        self.settings: dict = dict(DEFAULT_SETTINGS)
        self.engine = SleepTimerEngine(sleep_mode_label=_read_bc250_sleep_mode())
        self._devices: dict[str, OpenInputDevice] = {}
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._tick_task: Optional[asyncio.Task] = None
        self._scan_task: Optional[asyncio.Task] = None
        self._sleep_fallback_task: Optional[asyncio.Task] = None
        self._capturing = False
        self._capture_deadline = 0.0
        self._last_trigger_mono = 0.0

    def _settings_path(self) -> Path:
        return Path(decky.DECKY_PLUGIN_SETTINGS_DIR) / "settings.json"

    def _load_settings(self) -> None:
        path = self._settings_path()
        try:
            if path.exists():
                loaded = json.loads(path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    merged = dict(DEFAULT_SETTINGS)
                    merged.update(loaded)
                    self.settings = merged
        except Exception as err:
            decky.logger.warning("Failed to load settings: %s", err)
        self.engine.set_display_durations(
            self.settings.get("selection_display_sec", 4.0),
            self.settings.get("warning_display_sec", 8.0),
        )

    def _save_settings(self) -> None:
        path = self._settings_path()
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.settings, indent=2), encoding="utf-8")
            tmp.replace(path)
        except Exception as err:
            decky.logger.error("Failed to save settings: %s", err)

    def _full_state(self, timer_state: Optional[dict] = None) -> dict:
        if timer_state is None:
            timer_state = self.engine.snapshot()
        bound_code = self.settings.get("bound_key_code")
        bound_name = self.settings.get("bound_key_name") or (
            key_code_to_name(bound_code) if isinstance(bound_code, int) else ""
        )
        now = time.monotonic()
        capture_remaining = (
            max(0, int(self._capture_deadline - now + 0.999))
            if self._capturing and now < self._capture_deadline
            else 0
        )
        devices_summary = [
            {"name": d.name, "uniq": d.uniq, "path": d.path}
            for d in sorted(self._devices.values(), key=lambda x: x.path)
        ]
        sofabaton_connected = any(
            "sofabaton" in d.name.lower() for d in self._devices.values()
        )
        warning = KEY_WARNINGS.get(bound_code, "") if isinstance(bound_code, int) else ""
        return {
            **timer_state,
            "bound_key_code": bound_code,
            "bound_key_name": bound_name,
            "bound_key_label": format_key_label(bound_name) if bound_name else "",
            "bound_device_name": self.settings.get("bound_device_name", ""),
            "bound_device_uniq": self.settings.get("bound_device_uniq", ""),
            "match_only_bound_device": bool(
                self.settings.get("match_only_bound_device", True)
            ),
            "selection_display_sec": float(
                self.settings.get("selection_display_sec", 4.0)
            ),
            "warning_display_sec": float(
                self.settings.get("warning_display_sec", 8.0)
            ),
            "capturing": self._capturing and capture_remaining > 0,
            "capture_remaining": capture_remaining,
            "key_warning": warning,
            "sofabaton_connected": sofabaton_connected,
            "input_device_count": len(devices_summary),
            "input_devices": devices_summary,
            "preset_key_options": list(PRESET_KEY_OPTIONS),
        }

    async def _emit_state(self, timer_state: Optional[dict] = None) -> None:
        try:
            await decky.emit("sleep_timer_state", self._full_state(timer_state))
        except Exception as err:
            decky.logger.debug("Emit state error: %s", err)

    def _close_device(self, path: str) -> None:
        dev = self._devices.pop(path, None)
        if dev is None:
            return
        if self._loop is not None:
            try:
                self._loop.remove_reader(dev.fd)
            except Exception:
                pass
        try:
            os.close(dev.fd)
        except OSError:
            pass

    def _scan_input_devices(self) -> None:
        if self._loop is None:
            return
        sys_input = Path("/sys/class/input")
        if not sys_input.exists():
            return

        seen_paths: set[str] = set()
        for entry in sorted(sys_input.glob("event*")):
            dev_path = f"/dev/input/{entry.name}"
            seen_paths.add(dev_path)
            if dev_path in self._devices:
                continue
            dev_dir = entry / "device"
            name = _read_text(dev_dir / "name")
            uniq = _read_text(dev_dir / "uniq").lower()
            key_caps = _read_text(dev_dir / "capabilities" / "key")
            if not name or not _has_keyboard_keys(key_caps):
                continue
            lower_name = name.lower()
            if any(skip in lower_name for skip in ("hd-audio", "pc speaker", "video bus")):
                continue
            try:
                fd = os.open(dev_path, os.O_RDONLY | os.O_NONBLOCK)
            except OSError:
                continue
            dev = OpenInputDevice(path=dev_path, fd=fd, name=name, uniq=uniq)
            self._devices[dev_path] = dev
            self._loop.add_reader(fd, self._on_input_ready, dev_path)
            decky.logger.info("Listening on input device %s (%s, uniq=%s)", dev_path, name, uniq)

        for old_path in list(self._devices.keys()):
            if old_path not in seen_paths or not os.path.exists(old_path):
                decky.logger.info("Removing disconnected input device %s", old_path)
                self._close_device(old_path)

    def _on_input_ready(self, dev_path: str) -> None:
        dev = self._devices.get(dev_path)
        if dev is None:
            return
        try:
            data = os.read(dev.fd, 4096)
        except BlockingIOError:
            return
        except OSError:
            self._close_device(dev_path)
            return
        if not data:
            self._close_device(dev_path)
            return

        for ev_type, code, value in parse_input_events(data):
            if ev_type != EV_KEY or value != 1:
                continue
            self._handle_key_press(dev, code)

    def _handle_key_press(self, dev: OpenInputDevice, code: int) -> None:
        now = time.monotonic()
        if self._capturing:
            if now >= self._capture_deadline:
                self._capturing = False
            elif is_capture_key_code(code):
                key_name = key_code_to_name(code)
                self._capturing = False
                self._capture_deadline = 0.0
                self.settings["bound_key_code"] = code
                self.settings["bound_key_name"] = key_name
                self.settings["bound_device_name"] = dev.name
                self.settings["bound_device_uniq"] = dev.uniq
                self.settings["match_only_bound_device"] = bool(dev.uniq)
                self._save_settings()
                decky.logger.info(
                    "Captured remote key %s (%d) from %s (%s)",
                    key_name,
                    code,
                    dev.name,
                    dev.uniq,
                )
                if self._loop is not None:
                    self._loop.create_task(self._emit_state())
                return

        bound_code = self.settings.get("bound_key_code")
        if not isinstance(bound_code, int) or code != bound_code:
            return

        bound_uniq = (self.settings.get("bound_device_uniq") or "").lower()
        if self.settings.get("match_only_bound_device", True) and bound_uniq:
            if dev.uniq.lower() != bound_uniq:
                return

        if now - self._last_trigger_mono < 0.22:
            return
        self._last_trigger_mono = now

        decky.logger.info(
            "Remote key %s triggered cycle from %s",
            key_code_to_name(code),
            dev.name,
        )
        state = self.engine.cycle_preset()
        if self._loop is not None:
            self._loop.create_task(self._emit_state(state))

    async def _trigger_system_sleep(self) -> None:
        self.engine.sleep_mode_label = _read_bc250_sleep_mode()
        decky.logger.info(
            "Sleep timer expired; requesting Steam suspend (bc250-sleep mode: %s)",
            self.engine.sleep_mode_label,
        )
        try:
            await decky.emit("sleep_timer_trigger_sleep", {"mode": self.engine.sleep_mode_label})
        except Exception as err:
            decky.logger.warning("Failed to emit trigger_sleep event: %s", err)

        if self._sleep_fallback_task is not None and not self._sleep_fallback_task.done():
            self._sleep_fallback_task.cancel()
        self._sleep_fallback_task = asyncio.create_task(self._sleep_fallback())

    async def _sleep_fallback(self) -> None:
        start_mono = time.monotonic()
        start_boot = time.clock_gettime(time.CLOCK_BOOTTIME) if hasattr(time, "CLOCK_BOOTTIME") else start_mono
        await asyncio.sleep(4.0)
        end_mono = time.monotonic()
        end_boot = time.clock_gettime(time.CLOCK_BOOTTIME) if hasattr(time, "CLOCK_BOOTTIME") else end_mono
        if (end_boot - start_boot) - (end_mono - start_mono) > 3.0:
            return
        if self.engine.active:
            return
        try:
            check = await asyncio.to_thread(
                subprocess.run,
                ["systemctl", "is-active", "--quiet", "systemd-suspend.service"],
                env=_clean_env(),
                timeout=5,
            )
            if check.returncode == 0:
                return
            decky.logger.info("Steam suspend did not start within 4s; invoking systemctl suspend")
            await asyncio.to_thread(
                subprocess.run,
                ["systemctl", "suspend"],
                env=_clean_env(),
                timeout=15,
            )
        except Exception as err:
            decky.logger.error("Fallback systemctl suspend failed: %s", err)

    async def _tick_loop(self) -> None:
        while True:
            try:
                was_capturing = self._capturing
                if self._capturing and time.monotonic() >= self._capture_deadline:
                    self._capturing = False

                result = self.engine.tick()
                if result.changed or was_capturing != self._capturing or self._capturing:
                    await self._emit_state(result.state)
                if result.should_sleep:
                    await self._trigger_system_sleep()
            except Exception as err:
                decky.logger.error("Tick loop error: %s", err)
            await asyncio.sleep(0.5)

    async def _scan_loop(self) -> None:
        while True:
            try:
                self._scan_input_devices()
                self.engine.sleep_mode_label = _read_bc250_sleep_mode()
            except Exception as err:
                decky.logger.error("Input scan error: %s", err)
            await asyncio.sleep(3.0)

    async def _main(self) -> None:
        self._loop = asyncio.get_running_loop()
        self._load_settings()
        self.engine.sleep_mode_label = _read_bc250_sleep_mode()
        self._scan_input_devices()
        self._tick_task = asyncio.create_task(self._tick_loop())
        self._scan_task = asyncio.create_task(self._scan_loop())
        decky.logger.info(
            "BC-250 Sleep Timer backend started (bc250-sleep mode: %s)",
            self.engine.sleep_mode_label,
        )

    async def _unload(self) -> None:
        for task in (self._tick_task, self._scan_task, self._sleep_fallback_task):
            if task is not None and not task.done():
                task.cancel()
        for path in list(self._devices.keys()):
            self._close_device(path)
        decky.logger.info("BC-250 Sleep Timer backend unloaded")

    async def get_state(self) -> dict:
        self.engine.sleep_mode_label = _read_bc250_sleep_mode()
        return self._full_state()

    async def set_preset(self, minutes: int, show_overlay: bool = True) -> dict:
        state = self.engine.set_preset(int(minutes), show_overlay=bool(show_overlay))
        await self._emit_state(state)
        return self._full_state(state)

    async def cycle_preset(self) -> dict:
        state = self.engine.cycle_preset()
        await self._emit_state(state)
        return self._full_state(state)

    async def add_minutes(self, delta: int) -> dict:
        state = self.engine.add_minutes(int(delta))
        await self._emit_state(state)
        return self._full_state(state)

    async def start_capture(self, timeout_sec: int = 15) -> dict:
        self._scan_input_devices()
        self._capturing = True
        self._capture_deadline = time.monotonic() + max(5, min(30, int(timeout_sec)))
        await self._emit_state()
        return self._full_state()

    async def cancel_capture(self) -> dict:
        self._capturing = False
        self._capture_deadline = 0.0
        await self._emit_state()
        return self._full_state()

    async def set_manual_key(self, code: int) -> dict:
        code = int(code)
        self._capturing = False
        self._capture_deadline = 0.0
        key_name = key_code_to_name(code)
        self.settings["bound_key_code"] = code
        self.settings["bound_key_name"] = key_name
        sofabaton = next(
            (d for d in self._devices.values() if "sofabaton" in d.name.lower()),
            None,
        )
        if sofabaton is not None:
            self.settings["bound_device_name"] = "SofaBaton Remote"
            self.settings["bound_device_uniq"] = sofabaton.uniq
            self.settings["match_only_bound_device"] = bool(sofabaton.uniq)
        else:
            self.settings["bound_device_name"] = "Any Keyboard / Remote"
            self.settings["bound_device_uniq"] = ""
            self.settings["match_only_bound_device"] = False
        self._save_settings()
        await self._emit_state()
        return self._full_state()

    async def clear_binding(self) -> dict:
        self._capturing = False
        self._capture_deadline = 0.0
        self.settings["bound_key_code"] = None
        self.settings["bound_key_name"] = ""
        self.settings["bound_device_name"] = ""
        self.settings["bound_device_uniq"] = ""
        self._save_settings()
        await self._emit_state()
        return self._full_state()

    async def update_settings(
        self,
        match_only_bound_device: Optional[bool] = None,
        selection_display_sec: Optional[float] = None,
        warning_display_sec: Optional[float] = None,
    ) -> dict:
        if match_only_bound_device is not None:
            self.settings["match_only_bound_device"] = bool(match_only_bound_device)
        if selection_display_sec is not None:
            self.settings["selection_display_sec"] = max(
                2.0, min(15.0, float(selection_display_sec))
            )
        if warning_display_sec is not None:
            self.settings["warning_display_sec"] = max(
                3.0, min(30.0, float(warning_display_sec))
            )
        self.engine.set_display_durations(
            self.settings["selection_display_sec"],
            self.settings["warning_display_sec"],
        )
        self._save_settings()
        await self._emit_state()
        return self._full_state()

    async def preview_overlay(self, mode: str) -> dict:
        state = self.engine.start_preview(str(mode))
        await self._emit_state(state)
        return self._full_state(state)

    async def get_presets(self) -> list[int]:
        return list(PRESET_MINUTES)
