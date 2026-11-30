# Panel contrast correction — 30 November 2026

Control Center and Notification Center retain their glass appearance across
light/dark desktop appearance. Dynamic Island is unchanged.

The issue was theme inheritance: CFText/CFVI used the light theme's dark ink,
while the native Control Center material retained translucent dark glass.
The fix places an explicit `themed: false` boundary on Control Center content
and Notification Center content. Notification cards use inherited ink instead
of global palette colors. Their stack material also stays unchanged. Glass
widgets inside this boundary keep bright ink; desktop widgets continue to use
their independent appearance preference, and explicit light widget styles
remain explicit.

The attempted light Control Center material was discarded. No new white
background or changes to native blur, refraction, animation or geometry remain.

![Before on the left, corrected native capture on the right](review/control-center-theme-contrast.webp)

Validation: private Hyprland/Hyprglass session, real native panel, light/dark
switching, playing Snowfall through private MPRIS. Runtime inspection changed
inherited ink from `#d8000000` to `#ffffff` in light mode. Corrected 1920×1080
60 FPS desktop video and 440×580 60 FPS Control Center loop were recaptured;
WebP and Markdown GIF were regenerated. Mid-video frames were visually checked.
Notification Center's card and glass weather widget were also inspected in
both modes. Host session was not changed.

Reproduction uses `tools/presentation/refresh_control_capture.py` with an
existing private built-source studio. The general `capture_showcase.py` now
sets light/dark explicitly for both Control Center scenes. Only approved demo
files, notifications and music are used.
