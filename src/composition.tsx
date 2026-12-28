import { FC } from "react";

export const UI_COMPOSITION_NOTIFICATION = 1;

type UseUICompositionFn = (level: number, debugName?: string) => unknown;

interface DflGlobals {
  findVar?: (predicate: (val: unknown) => boolean) => unknown;
  findModuleChild?: (predicate: (mod: Record<string, unknown>) => unknown) => unknown;
}

let cachedHook: UseUICompositionFn | null | undefined = undefined;

function isCompositionHook(fn: unknown): fn is UseUICompositionFn {
  if (typeof fn !== "function") return false;
  try {
    const src = Function.prototype.toString.call(fn);
    return (
      src.includes("AddMinimumCompositionStateRequest") &&
      src.includes("ChangeMinimumCompositionStateRequest") &&
      src.includes("RemoveMinimumCompositionStateRequest") &&
      !src.includes("m_mapCompositionStateRequests")
    );
  } catch {
    return false;
  }
}

function resolveUseUIComposition(): UseUICompositionFn | null {
  if (cachedHook !== undefined) return cachedHook;
  const dfl = (window as unknown as { DFL?: DflGlobals }).DFL;
  if (!dfl) return null;

  try {
    if (typeof dfl.findVar === "function") {
      const found = dfl.findVar(isCompositionHook);
      if (isCompositionHook(found)) {
        cachedHook = found;
        return cachedHook;
      }
    }
  } catch {
  }

  try {
    if (typeof dfl.findModuleChild === "function") {
      const found = dfl.findModuleChild((mod) => {
        if (!mod || typeof mod !== "object") return undefined;
        for (const key of Object.keys(mod)) {
          let val: unknown;
          try {
            val = mod[key];
          } catch {
            continue;
          }
          if (isCompositionHook(val)) return val;
        }
        return undefined;
      });
      if (isCompositionHook(found)) {
        cachedHook = found;
        return cachedHook;
      }
    }
  } catch {
  }

  cachedHook = null;
  return null;
}

export const CompositionRequest: FC<{ level: number; name?: string }> = ({
  level,
  name = "SleepTimerOverlay",
}) => {
  const hook = resolveUseUIComposition();
  if (hook) {
    hook(level, name);
  }
  return null;
};
