export interface KeyOption {
  code: number;
  name: string;
  label: string;
}

export interface InputDeviceInfo {
  name: string;
  uniq: string;
  path: string;
}

export type OverlayMode = "hidden" | "selection" | "warning" | "countdown" | "sleeping";

export interface SleepTimerState {
  active: boolean;
  preset_minutes: number;
  preset_label: string;
  remaining_seconds: number;
  countdown_total_seconds: number;
  overlay_mode: OverlayMode;
  overlay_visible: boolean;
  overlay_seq: number;
  preview: boolean;
  sleep_mode_label: string;
  presets: number[];
  bound_key_code: number | null;
  bound_key_name: string;
  bound_key_label: string;
  bound_device_name: string;
  bound_device_uniq: string;
  match_only_bound_device: boolean;
  selection_display_sec: number;
  warning_display_sec: number;
  capturing: boolean;
  capture_remaining: number;
  key_warning: string;
  sofabaton_connected: boolean;
  input_device_count: number;
  input_devices: InputDeviceInfo[];
  preset_key_options: KeyOption[];
}

export const INITIAL_STATE: SleepTimerState = {
  active: false,
  preset_minutes: 0,
  preset_label: "Off",
  remaining_seconds: 0,
  countdown_total_seconds: 60,
  overlay_mode: "hidden",
  overlay_visible: false,
  overlay_seq: 0,
  preview: false,
  sleep_mode_label: "hibernate",
  presets: [0, 30, 60, 120, 180, 240],
  bound_key_code: null,
  bound_key_name: "",
  bound_key_label: "",
  bound_device_name: "",
  bound_device_uniq: "",
  match_only_bound_device: true,
  selection_display_sec: 4,
  warning_display_sec: 8,
  capturing: false,
  capture_remaining: 0,
  key_warning: "",
  sofabaton_connected: false,
  input_device_count: 0,
  input_devices: [],
  preset_key_options: [],
};

export function formatCountdown(totalSeconds: number): string {
  const sec = Math.max(0, Math.floor(totalSeconds));
  const hours = Math.floor(sec / 3600);
  const minutes = Math.floor((sec % 3600) / 60);
  const seconds = sec % 60;
  const pad = (n: number) => String(n).padStart(2, "0");
  if (hours > 0) {
    return `${hours}:${pad(minutes)}:${pad(seconds)}`;
  }
  return `${minutes}:${pad(seconds)}`;
}

export function formatShortPreset(minutes: number): string {
  if (minutes <= 0) return "Off";
  if (minutes < 60) return `${minutes}m`;
  const hours = Math.floor(minutes / 60);
  const rem = minutes % 60;
  return rem === 0 ? `${hours}h` : `${hours}h${rem}m`;
}

export function sleepActionNoun(mode: string): string {
  return mode === "hibernate" ? "Hibernate" : "Sleep";
}

export function sleepActionGerund(mode: string): string {
  return mode === "hibernate" ? "Hibernating" : "Sleeping";
}
