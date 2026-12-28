import React, { FC, useEffect, useState } from "react";
import { sleepTimerStore } from "./api";
import { CompositionRequest, UI_COMPOSITION_NOTIFICATION } from "./composition";
import {
  formatCountdown,
  formatShortPreset,
  OverlayMode,
  sleepActionGerund,
  sleepActionNoun,
  SleepTimerState,
} from "./types";

const MoonIcon: FC<{ color: string }> = ({ color }) => (
  <svg width="20" height="20" viewBox="0 0 24 24" fill="none">
    <path
      d="M20.354 15.354A9 9 0 0 1 8.646 3.646 9.003 9.003 0 0 0 12 21a9.003 9.003 0 0 0 8.354-5.646Z"
      fill={color}
      stroke={color}
      strokeWidth="1.5"
      strokeLinecap="round"
      strokeLinejoin="round"
    />
  </svg>
);

const WarningIcon: FC<{ color: string }> = ({ color }) => (
  <svg width="20" height="20" viewBox="0 0 24 24" fill="none">
    <circle cx="12" cy="12" r="9" stroke={color} strokeWidth="2" />
    <path d="M12 7v5l3 2" stroke={color} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

const PowerIcon: FC<{ color: string }> = ({ color }) => (
  <svg width="20" height="20" viewBox="0 0 24 24" fill="none">
    <path d="M12 3v8" stroke={color} strokeWidth="2.2" strokeLinecap="round" />
    <path
      d="M6.8 6.8a7.5 7.5 0 1 0 10.4 0"
      stroke={color}
      strokeWidth="2.2"
      strokeLinecap="round"
    />
  </svg>
);

interface Palette {
  accent: string;
  accentSoft: string;
  accentGlow: string;
  eyebrow: string;
  border: string;
}

function getPalette(mode: OverlayMode, isOff: boolean): Palette {
  if (mode === "warning") {
    return {
      accent: "#f5a623",
      accentSoft: "rgba(245, 166, 35, 0.16)",
      accentGlow: "rgba(245, 166, 35, 0.35)",
      eyebrow: "#f8c56b",
      border: "rgba(245, 166, 35, 0.32)",
    };
  }
  if (mode === "countdown" || mode === "sleeping") {
    return {
      accent: "#e8534a",
      accentSoft: "rgba(232, 83, 74, 0.18)",
      accentGlow: "rgba(232, 83, 74, 0.42)",
      eyebrow: "#ff8c85",
      border: "rgba(232, 83, 74, 0.38)",
    };
  }
  if (isOff) {
    return {
      accent: "#7c8896",
      accentSoft: "rgba(124, 136, 150, 0.16)",
      accentGlow: "rgba(124, 136, 150, 0.22)",
      eyebrow: "#9aa5b1",
      border: "rgba(255, 255, 255, 0.12)",
    };
  }
  return {
    accent: "#1a9fff",
    accentSoft: "rgba(26, 159, 255, 0.18)",
    accentGlow: "rgba(26, 159, 255, 0.35)",
    eyebrow: "#7ac6ff",
    border: "rgba(26, 159, 255, 0.32)",
  };
}

export const SleepTimerOverlay: FC = () => {
  const [state, setState] = useState<SleepTimerState>(() => sleepTimerStore.getState());
  const [renderedState, setRenderedState] = useState<SleepTimerState>(() =>
    sleepTimerStore.getState()
  );
  const [mounted, setMounted] = useState<boolean>(false);
  const [shown, setShown] = useState<boolean>(false);

  useEffect(() => {
    return sleepTimerStore.subscribe(setState);
  }, []);

  useEffect(() => {
    if (state.overlay_visible) {
      setRenderedState(state);
      setMounted(true);
      const raf = window.requestAnimationFrame(() => setShown(true));
      return () => window.cancelAnimationFrame(raf);
    }
    setShown(false);
    const timer = window.setTimeout(() => setMounted(false), 240);
    return () => window.clearTimeout(timer);
  }, [state]);

  if (!mounted) {
    return null;
  }

  const display = state.overlay_visible ? state : renderedState;
  const mode = display.overlay_mode === "hidden" ? "selection" : display.overlay_mode;
  const isOff = mode === "selection" && display.preset_minutes <= 0;
  const palette = getPalette(mode, isOff);
  const verbNoun = sleepActionNoun(display.sleep_mode_label);
  const verbGerund = sleepActionGerund(display.sleep_mode_label);

  let eyebrowText = "SLEEP TIMER";
  if (mode === "warning") {
    eyebrowText = `${verbNoun.toUpperCase()} WARNING`;
  } else if (mode === "countdown") {
    eyebrowText = `${verbGerund.toUpperCase()} SOON`;
  } else if (mode === "sleeping") {
    eyebrowText = verbGerund.toUpperCase();
  }
  if (display.preview) {
    eyebrowText = `${eyebrowText} · PREVIEW`;
  }

  let primaryText = display.preset_label;
  let secondaryText = "";
  if (mode === "selection") {
    primaryText = isOff ? "Off" : display.preset_label;
    secondaryText = isOff ? "Timer cancelled" : `${verbNoun} in ${formatCountdown(display.remaining_seconds)}`;
  } else if (mode === "warning") {
    primaryText = formatCountdown(display.remaining_seconds);
    secondaryText = `until ${verbNoun.toLowerCase()}`;
  } else if (mode === "countdown") {
    primaryText = formatCountdown(display.remaining_seconds);
    secondaryText = `until ${verbNoun.toLowerCase()}`;
  } else if (mode === "sleeping") {
    primaryText = `${verbGerund}…`;
    secondaryText = "BC-250 Sleep";
  }

  const hintText = display.bound_key_label
    ? `Press ${display.bound_key_label} on remote to extend or cancel`
    : "Open Sleep Timer in Quick Access to cancel";

  const countdownTotal = Math.max(1, display.countdown_total_seconds || 60);
  const progressPct =
    mode === "countdown"
      ? Math.max(0, Math.min(100, (display.remaining_seconds / countdownTotal) * 100))
      : mode === "sleeping"
        ? 0
        : 100;

  return (
    <>
      <CompositionRequest level={UI_COMPOSITION_NOTIFICATION} name="BC250SleepTimerOverlay" />
      <div
        id="bc250-sleep-timer-overlay"
        style={{
          position: "fixed",
          top: "52px",
          right: "26px",
          zIndex: 9999,
          pointerEvents: "none",
          fontFamily: '"Motiva Sans", "Noto Sans", Arial, sans-serif',
          fontVariantNumeric: "tabular-nums",
          opacity: shown ? 1 : 0,
          transform: shown ? "translate3d(0, 0, 0) scale(1)" : "translate3d(18px, 0, 0) scale(0.98)",
          transition:
            "opacity 210ms cubic-bezier(0.16, 1, 0.3, 1), transform 210ms cubic-bezier(0.16, 1, 0.3, 1)",
        }}
      >
        <div
          style={{
            position: "relative",
            width: "312px",
            borderRadius: "6px",
            overflow: "hidden",
            background:
              "linear-gradient(145deg, rgba(35, 42, 54, 0.95) 0%, rgba(18, 22, 30, 0.97) 100%)",
            border: `1px solid ${palette.border}`,
            boxShadow: `0 14px 36px rgba(0, 0, 0, 0.62), inset 0 1px 0 rgba(255, 255, 255, 0.09)`,
            backdropFilter: "blur(18px)",
            color: "#f2f5f8",
          }}
        >
          <div
            style={{
              position: "absolute",
              top: 0,
              bottom: 0,
              left: 0,
              width: "4px",
              background: palette.accent,
              boxShadow: `0 0 12px ${palette.accentGlow}`,
            }}
          />

          <div
            style={{
              padding: "13px 16px 13px 18px",
              display: "flex",
              flexDirection: "column",
              gap: "10px",
            }}
          >
            <div
              style={{
                display: "flex",
                alignItems: "center",
                gap: "12px",
              }}
            >
              <div
                style={{
                  width: "38px",
                  height: "38px",
                  borderRadius: "6px",
                  background: palette.accentSoft,
                  border: `1px solid ${palette.border}`,
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  flexShrink: 0,
                }}
              >
                {mode === "warning" ? (
                  <WarningIcon color={palette.accent} />
                ) : mode === "countdown" || mode === "sleeping" ? (
                  <PowerIcon color={palette.accent} />
                ) : (
                  <MoonIcon color={palette.accent} />
                )}
              </div>

              <div
                style={{
                  display: "flex",
                  flexDirection: "column",
                  flex: 1,
                  minWidth: 0,
                }}
              >
                <div
                  style={{
                    fontSize: "10px",
                    fontWeight: 700,
                    letterSpacing: "0.13em",
                    textTransform: "uppercase",
                    color: palette.eyebrow,
                    lineHeight: 1.2,
                    marginBottom: "2px",
                  }}
                >
                  {eyebrowText}
                </div>

                <div
                  style={{
                    display: "flex",
                    alignItems: "baseline",
                    justifyContent: "space-between",
                    gap: "8px",
                  }}
                >
                  <div
                    style={{
                      fontSize: mode === "countdown" ? "26px" : "22px",
                      fontWeight: 700,
                      color: "#f5f7fa",
                      lineHeight: 1.1,
                      letterSpacing: mode === "countdown" ? "0.02em" : "-0.01em",
                    }}
                  >
                    {primaryText}
                  </div>
                  {secondaryText && (
                    <div
                      style={{
                        fontSize: "12px",
                        fontWeight: 500,
                        color: "#9aa5b4",
                        whiteSpace: "nowrap",
                      }}
                    >
                      {secondaryText}
                    </div>
                  )}
                </div>
              </div>
            </div>

            {mode === "selection" && (
              <div
                style={{
                  display: "grid",
                  gridTemplateColumns: `repeat(${display.presets.length}, 1fr)`,
                  gap: "4px",
                  paddingTop: "2px",
                }}
              >
                {display.presets.map((minutes) => {
                  const selected = minutes === display.preset_minutes;
                  const activeBg =
                    minutes === 0 ? "rgba(124, 136, 150, 0.34)" : "#1a9fff";
                  return (
                    <div
                      key={minutes}
                      style={{
                        textAlign: "center",
                        padding: "4px 2px",
                        borderRadius: "3px",
                        fontSize: "11px",
                        fontWeight: selected ? 700 : 500,
                        color: selected ? "#ffffff" : "#8a95a5",
                        background: selected ? activeBg : "rgba(255, 255, 255, 0.055)",
                        border: selected
                          ? `1px solid ${minutes === 0 ? "rgba(255,255,255,0.22)" : "rgba(122, 198, 255, 0.55)"}`
                          : "1px solid rgba(255, 255, 255, 0.04)",
                      }}
                    >
                      {formatShortPreset(minutes)}
                    </div>
                  );
                })}
              </div>
            )}

            {(mode === "warning" || mode === "countdown") && (
              <div
                style={{
                  fontSize: "11px",
                  color: "#a7b1bf",
                  lineHeight: 1.3,
                  borderTop: "1px solid rgba(255, 255, 255, 0.07)",
                  paddingTop: "7px",
                }}
              >
                {hintText}
              </div>
            )}
          </div>

          {(mode === "countdown" || mode === "sleeping") && (
            <div
              style={{
                width: "100%",
                height: "3px",
                background: "rgba(255, 255, 255, 0.08)",
              }}
            >
              <div
                style={{
                  height: "100%",
                  width: `${progressPct}%`,
                  background: "linear-gradient(90deg, #e8534a 0%, #ff7a6b 100%)",
                  transition: "width 450ms linear",
                }}
              />
            </div>
          )}
        </div>
      </div>
    </>
  );
};
