import React from "react";
import { definePlugin, routerHook } from "@decky/api";
import { staticClasses } from "@decky/ui";
import { FaMoon } from "react-icons/fa";
import { sleepTimerStore } from "./api";
import { SleepTimerOverlay } from "./overlay";
import { SleepTimerPanel } from "./panel";

const OVERLAY_COMPONENT_NAME = "BC250SleepTimerOverlay";

export default definePlugin(() => {
  sleepTimerStore.start();
  routerHook.addGlobalComponent(OVERLAY_COMPONENT_NAME, () => <SleepTimerOverlay />);

  return {
    name: "Sleep Timer",
    titleView: <div className={staticClasses.Title}>Sleep Timer</div>,
    content: <SleepTimerPanel />,
    icon: <FaMoon />,
    alwaysRender: true,
    onDismount() {
      routerHook.removeGlobalComponent(OVERLAY_COMPONENT_NAME);
      sleepTimerStore.stop();
    },
  };
});
