# BC-250 Sleep Timer

Decky Loader plugin for the AMD BC-250 providing an extended sleep timer (**Off**, **30 min**, **1 hr**, **2 hr**, **3 hr**, **4 hr**), SofaBaton remote button cycling, and a Steam Big Picture Mode top-right HUD overlay.

## Features

- **Extended presets:** `Off`, `30 min`, `1 hr`, `2 hr`, `3 hr`, `4 hr` plus quick `+15 min` extension.
- **Safe BC-250 sleep/hibernate:** Calls Steam's `SuspendPC()` (with a `systemctl suspend` fallback) so `bc250-sleep` handles hibernation or S3 sleep cleanly. Automatically resets on wake.
- **SofaBaton remote integration:** Listens to Linux `evdev` input devices (including both `Sofabaton04E36 Keyboard` and `Sofabaton04E36 Consumer Control`, surviving Bluetooth reconnects). Bind any button via live capture or preset selection.
- **Steam Big Picture Mode top-right overlay:**
  - Shows current preset and cycle step indicator pills (`Off · 30m · 1h · 2h · 3h · 4h`) briefly when cycling, then fades out.
  - Pops up an amber warning banner at **5 minutes remaining**, then hides again.
  - Shows a persistent red countdown banner with a live progress bar during the **final minute** until sleep/hibernate.
  - Requests Steam's `UIComposition.Notification` layer while visible so gamescope composites it over running games and apps without stealing focus.

## Development

```bash
bun install
bun run check
bun run build
bun run test
```
