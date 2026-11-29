# MacShell comparison, 2026-11-29

Reference: 0-ss/MacShell a4144b3db29f9c075545524efc268e6f66e77ba5.

Implemented: neutral application/Apple/notification/shelf menus, no shelf live
capture or per-frame position tracking, inset Settings row content, selected
option checkmarks and aligned popup origin, reduced-motion-aware selector fades.

Existing functionality to preserve: ControlCatalog already supplies the Control
Center gallery and drag layout; the shell already has Spotlight, clipboard,
emoji, screenshot, screen recording, desktop widgets, window previews and media
controls. These are not missing features simply because MacShell also has them.

Excluded: calendar replacing Notification Center, dust dissolve, ColorOS 17
Control Center OutBack entrance (explicitly identified in MacShell source),
replacement of the existing lock/security implementation, installation scripts.

Validation completed: isolated temporary-source material adapter regression,
Settings text parser tests, Python syntax and Nix parse. No session activation.

Outstanding: rendered side-by-side captures; frame timing under interrupted
Control Center/menu transitions; theme and scale interaction tests; complete
tray/desktop/download context-menu material audit. Static checks are not visual
acceptance. This document does not claim the full design plan is complete.
