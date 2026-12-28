import { addEventListener, callable, removeEventListener } from "@decky/api";
import { INITIAL_STATE, SleepTimerState } from "./types";

export const apiGetState = callable<[], SleepTimerState>("get_state");
export const apiSetPreset = callable<[number, boolean?], SleepTimerState>("set_preset");
export const apiCyclePreset = callable<[], SleepTimerState>("cycle_preset");
export const apiAddMinutes = callable<[number], SleepTimerState>("add_minutes");
export const apiStartCapture = callable<[number?], SleepTimerState>("start_capture");
export const apiCancelCapture = callable<[], SleepTimerState>("cancel_capture");
export const apiSetManualKey = callable<[number], SleepTimerState>("set_manual_key");
export const apiClearBinding = callable<[], SleepTimerState>("clear_binding");
export const apiUpdateSettings = callable<
  [boolean | null, number | null, number | null],
  SleepTimerState
>("update_settings");
export const apiPreviewOverlay = callable<[string], SleepTimerState>("preview_overlay");

type Listener = (state: SleepTimerState) => void;

interface SteamClientWindow {
  SteamClient?: {
    System?: {
      SuspendPC?: () => void;
    };
  };
}

export class SleepTimerStore {
  private state: SleepTimerState = INITIAL_STATE;
  private listeners: Set<Listener> = new Set();
  private stateListener: ((state: SleepTimerState) => void) | null = null;
  private sleepListener: ((payload: { mode?: string }) => void) | null = null;
  private started = false;

  getState(): SleepTimerState {
    return this.state;
  }

  subscribe(listener: Listener): () => void {
    this.listeners.add(listener);
    listener(this.state);
    return () => {
      this.listeners.delete(listener);
    };
  }

  private setState(next: SleepTimerState): void {
    if (!next || typeof next !== "object") return;
    this.state = next;
    this.listeners.forEach((fn) => fn(this.state));
  }

  start(): void {
    if (this.started) return;
    this.started = true;

    this.stateListener = addEventListener<[SleepTimerState]>(
      "sleep_timer_state",
      (nextState) => {
        this.setState(nextState);
      }
    );

    this.sleepListener = addEventListener<[{ mode?: string }]>(
      "sleep_timer_trigger_sleep",
      () => {
        const win = window as unknown as SteamClientWindow;
        try {
          win.SteamClient?.System?.SuspendPC?.();
        } catch (err) {
          console.error("[SleepTimer] SuspendPC failed:", err);
        }
      }
    );

    void this.refresh();
  }

  stop(): void {
    if (!this.started) return;
    this.started = false;
    if (this.stateListener) {
      removeEventListener("sleep_timer_state", this.stateListener);
      this.stateListener = null;
    }
    if (this.sleepListener) {
      removeEventListener("sleep_timer_trigger_sleep", this.sleepListener);
      this.sleepListener = null;
    }
  }

  async refresh(): Promise<void> {
    try {
      const next = await apiGetState();
      this.setState(next);
    } catch (err) {
      console.error("[SleepTimer] get_state failed:", err);
    }
  }

  async setPreset(minutes: number, showOverlay = true): Promise<void> {
    const next = await apiSetPreset(minutes, showOverlay);
    this.setState(next);
  }

  async cyclePreset(): Promise<void> {
    const next = await apiCyclePreset();
    this.setState(next);
  }

  async addMinutes(delta: number): Promise<void> {
    const next = await apiAddMinutes(delta);
    this.setState(next);
  }

  async startCapture(timeoutSec = 15): Promise<void> {
    const next = await apiStartCapture(timeoutSec);
    this.setState(next);
  }

  async cancelCapture(): Promise<void> {
    const next = await apiCancelCapture();
    this.setState(next);
  }

  async setManualKey(code: number): Promise<void> {
    const next = await apiSetManualKey(code);
    this.setState(next);
  }

  async clearBinding(): Promise<void> {
    const next = await apiClearBinding();
    this.setState(next);
  }

  async updateSettings(opts: {
    matchOnlyBoundDevice?: boolean;
    selectionDisplaySec?: number;
    warningDisplaySec?: number;
  }): Promise<void> {
    const next = await apiUpdateSettings(
      opts.matchOnlyBoundDevice ?? null,
      opts.selectionDisplaySec ?? null,
      opts.warningDisplaySec ?? null
    );
    this.setState(next);
  }

  async previewOverlay(mode: "selection" | "warning" | "countdown"): Promise<void> {
    const next = await apiPreviewOverlay(mode);
    this.setState(next);
  }
}

export const sleepTimerStore = new SleepTimerStore();
