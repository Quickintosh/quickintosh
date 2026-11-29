# Real About window and Tahoe menu glyph

Reference inspected: native macOS 26 Tahoe screenshot at
https://media.512pixels.net/downloads/macos-screenshots/26/26-Tahoe-About-This-Mac-Menu-scaled.png
The About command uses an outlined laptop with an empty screen. The old filled
SVG became a solid black block under hover colorization. A new AI-generated PNG
keeps an empty screen and uses the same foreground color as the menu label.
AI source was cropped and downsampled for integration, not drawn procedurally.

The previous About view was a screen-sized overlay PanelWindow with an outside
MouseArea. It intercepted desktop input and was not a movable native toplevel.
It is now a FloatingWindow with equal minimum/maximum size (340×420), a system
move request from the card background, close control, and More Info action.
A title-specific Hyprland rule makes it floating and centered without keeping
focus locked. The overlay and outside click shield no longer exist.

Hardware facts have fixed label and value columns, top-aligned for each row.
Values wrap without two-line truncation. The GPU shown in the user's screenshot
now occupies three complete lines. Data is collected only while the window exists.

Private validation: `tests/check_about_window_ui.py`, separate headless Sway,
HOME/runtime/D-Bus. It verifies native xdg_shell mapping, compositor movement,
equal size hints, row coordinates, move-request signal, More Info click, input
to another toplevel, close and reopen. Physical pointer drag is represented by
a QtTest press invoking startSystemMove plus a separate compositor movement
check; it does not claim a physical pointer gesture was recorded. Sway's forced
IPC resize can bypass client size hints, so that is not reported as a passing
interactive-resize test. All checks in the final script passed.

Menu render was inspected in both normal and hover states. No local compilation
or user-screen test windows were used.
Artifacts: ~/.local/state/quickintosh/reviews/native-about-20261129/
