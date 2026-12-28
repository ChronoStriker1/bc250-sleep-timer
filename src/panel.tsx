import {
  ButtonItem,
  DialogButton,
  DropdownItem,
  Focusable,
  PanelSection,
  PanelSectionRow,
  SliderField,
  ToggleField,
} from "@decky/ui";
import React, { FC, useEffect, useState } from "react";
import { sleepTimerStore } from "./api";
import {
  formatCountdown,
  formatShortPreset,
  sleepActionNoun,
  SleepTimerState,
} from "./types";

export const SleepTimerPanel: FC = () => {
  const [state, setState] = useState<SleepTimerState>(() => sleepTimerStore.getState());

  useEffect(() => {
    const unsub = sleepTimerStore.subscribe(setState);
    void sleepTimerStore.refresh();
    return unsub;
  }, []);

  const verbNoun = sleepActionNoun(state.sleep_mode_label);
  const keyDropdownOptions = state.preset_key_options.map((opt) => ({
    data: opt.code,
    label: opt.label,
  }));

  const statusColor = state.active
    ? state.remaining_seconds <= 60
      ? "#e8534a"
      : state.remaining_seconds <= 300
        ? "#f5a623"
        : "#1a9fff"
    : "#8b95a2";

  return (
    <div>
      <PanelSection title="Sleep Timer">
        <PanelSectionRow>
          <div
            style={{
              width: "100%",
              padding: "10px 12px",
              borderRadius: "4px",
              background: "rgba(255, 255, 255, 0.05)",
              borderLeft: `3px solid ${statusColor}`,
              display: "flex",
              flexDirection: "column",
              gap: "4px",
              fontVariantNumeric: "tabular-nums",
            }}
          >
            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "baseline",
              }}
            >
              <span style={{ fontSize: "12px", color: "#9aa5b4", fontWeight: 600 }}>
                {state.active ? `${verbNoun} in` : "Timer status"}
              </span>
              <span
                style={{
                  fontSize: "11px",
                  color: "#7f8b99",
                  textTransform: "uppercase",
                  letterSpacing: "0.06em",
                }}
              >
                BC-250 · {verbNoun}
              </span>
            </div>
            <div
              style={{
                fontSize: "22px",
                fontWeight: 700,
                color: state.active ? "#ffffff" : "#9aa5b4",
                lineHeight: 1.15,
              }}
            >
              {state.active ? formatCountdown(state.remaining_seconds) : "Off"}
            </div>
          </div>
        </PanelSectionRow>

        <PanelSectionRow>
          <Focusable
            flow-children="row"
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(3, 1fr)",
              gap: "6px",
              width: "100%",
              padding: "4px 0",
            }}
          >
            {state.presets.map((minutes) => {
              const isSelected =
                (minutes === 0 && !state.active) ||
                (state.active && state.preset_minutes === minutes);
              return (
                <DialogButton
                  key={minutes}
                  onClick={() => void sleepTimerStore.setPreset(minutes, true)}
                  style={{
                    minWidth: 0,
                    padding: "8px 4px",
                    fontSize: "13px",
                    fontWeight: isSelected ? 700 : 500,
                    background: isSelected
                      ? minutes === 0
                        ? "rgba(124, 136, 150, 0.45)"
                        : "#1a9fff"
                      : undefined,
                    color: isSelected ? "#ffffff" : undefined,
                  }}
                >
                  {formatShortPreset(minutes)}
                </DialogButton>
              );
            })}
          </Focusable>
        </PanelSectionRow>

        {state.active && (
          <PanelSectionRow>
            <Focusable
              flow-children="row"
              style={{
                display: "grid",
                gridTemplateColumns: "1fr 1fr",
                gap: "6px",
                width: "100%",
              }}
            >
              <DialogButton
                onClick={() => void sleepTimerStore.addMinutes(15)}
                style={{ minWidth: 0, padding: "7px 6px", fontSize: "12px" }}
              >
                +15 min
              </DialogButton>
              <DialogButton
                onClick={() => void sleepTimerStore.setPreset(0, true)}
                style={{ minWidth: 0, padding: "7px 6px", fontSize: "12px" }}
              >
                Turn Off
              </DialogButton>
            </Focusable>
          </PanelSectionRow>
        )}

        <PanelSectionRow>
          <ButtonItem
            layout="below"
            onClick={() => void sleepTimerStore.cyclePreset()}
          >
            Cycle Preset & Show Overlay
          </ButtonItem>
        </PanelSectionRow>
      </PanelSection>

      <PanelSection title="SofaBaton Remote">
        <PanelSectionRow>
          <div
            style={{
              width: "100%",
              padding: "8px 10px",
              borderRadius: "4px",
              background: "rgba(255, 255, 255, 0.04)",
              fontSize: "12px",
              display: "flex",
              flexDirection: "column",
              gap: "4px",
            }}
          >
            <div style={{ display: "flex", justifyContent: "space-between" }}>
              <span style={{ color: "#9aa5b4" }}>Bound Button</span>
              <span style={{ color: "#ffffff", fontWeight: 600 }}>
                {state.bound_key_label ? `${state.bound_key_label} (${state.bound_key_name})` : "Not set"}
              </span>
            </div>
            {state.bound_device_name && (
              <div style={{ display: "flex", justifyContent: "space-between" }}>
                <span style={{ color: "#9aa5b4" }}>Device</span>
                <span style={{ color: "#c8d0da" }}>{state.bound_device_name}</span>
              </div>
            )}
            <div style={{ display: "flex", justifyContent: "space-between" }}>
              <span style={{ color: "#9aa5b4" }}>SofaBaton</span>
              <span
                style={{
                  color: state.sofabaton_connected ? "#59bf40" : "#9aa5b4",
                  fontWeight: 600,
                }}
              >
                {state.sofabaton_connected ? "Connected" : "Not detected"}
              </span>
            </div>
          </div>
        </PanelSectionRow>

        {state.key_warning && (
          <PanelSectionRow>
            <div
              style={{
                width: "100%",
                padding: "8px 10px",
                borderRadius: "4px",
                background: "rgba(245, 166, 35, 0.14)",
                border: "1px solid rgba(245, 166, 35, 0.35)",
                color: "#ffd07a",
                fontSize: "11px",
                lineHeight: 1.35,
              }}
            >
              {state.key_warning}
            </div>
          </PanelSectionRow>
        )}

        <PanelSectionRow>
          {state.capturing ? (
            <ButtonItem
              layout="below"
              description={`Press your chosen button on the SofaBaton remote (${state.capture_remaining}s)`}
              onClick={() => void sleepTimerStore.cancelCapture()}
            >
              Cancel Capture
            </ButtonItem>
          ) : (
            <ButtonItem
              layout="below"
              description="Map an unused key (such as F9, F10, Pause, or Scroll Lock) in the SofaBaton app, then press it here."
              onClick={() => void sleepTimerStore.startCapture(15)}
            >
              Capture Remote Button
            </ButtonItem>
          )}
        </PanelSectionRow>

        {keyDropdownOptions.length > 0 && (
          <PanelSectionRow>
            <DropdownItem
              label="Or Pick Key"
              rgOptions={keyDropdownOptions}
              selectedOption={state.bound_key_code ?? undefined}
              strDefaultLabel="Select key…"
              onChange={(opt) => {
                if (typeof opt.data === "number") {
                  void sleepTimerStore.setManualKey(opt.data);
                }
              }}
            />
          </PanelSectionRow>
        )}

        {state.bound_device_uniq && (
          <PanelSectionRow>
            <ToggleField
              label="Only Bound Remote"
              description="Ignore matching keys from other keyboards."
              checked={state.match_only_bound_device}
              onChange={(checked) =>
                void sleepTimerStore.updateSettings({ matchOnlyBoundDevice: checked })
              }
            />
          </PanelSectionRow>
        )}

        {state.bound_key_code !== null && (
          <PanelSectionRow>
            <ButtonItem
              layout="below"
              onClick={() => void sleepTimerStore.clearBinding()}
            >
              Clear Remote Binding
            </ButtonItem>
          </PanelSectionRow>
        )}
      </PanelSection>

      <PanelSection title="Overlay">
        <PanelSectionRow>
          <SliderField
            label="Selection Banner"
            description="Seconds shown after cycling presets"
            value={Math.round(state.selection_display_sec)}
            min={2}
            max={10}
            step={1}
            showValue
            valueSuffix="s"
            onChange={(val) =>
              void sleepTimerStore.updateSettings({ selectionDisplaySec: val })
            }
          />
        </PanelSectionRow>

        <PanelSectionRow>
          <SliderField
            label="5-Min Warning"
            description="Seconds shown when 5 minutes remain"
            value={Math.round(state.warning_display_sec)}
            min={4}
            max={15}
            step={1}
            showValue
            valueSuffix="s"
            onChange={(val) =>
              void sleepTimerStore.updateSettings({ warningDisplaySec: val })
            }
          />
        </PanelSectionRow>

        <PanelSectionRow>
          <Focusable
            flow-children="row"
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(3, 1fr)",
              gap: "6px",
              width: "100%",
            }}
          >
            <DialogButton
              onClick={() => void sleepTimerStore.previewOverlay("selection")}
              style={{ minWidth: 0, padding: "7px 4px", fontSize: "11px" }}
            >
              Test HUD
            </DialogButton>
            <DialogButton
              onClick={() => void sleepTimerStore.previewOverlay("warning")}
              style={{ minWidth: 0, padding: "7px 4px", fontSize: "11px" }}
            >
              Test 5m
            </DialogButton>
            <DialogButton
              onClick={() => void sleepTimerStore.previewOverlay("countdown")}
              style={{ minWidth: 0, padding: "7px 4px", fontSize: "11px" }}
            >
              Test 1m
            </DialogButton>
          </Focusable>
        </PanelSectionRow>
      </PanelSection>
    </div>
  );
};
