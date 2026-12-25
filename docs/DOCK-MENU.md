# Dock icon menu

A secondary click (or Control-click) on a Dock icon opens `tahoedock/DockMenu.qml`.
`tahoedock/DockMenuModel.js` decides what it lists; it is pure data and is covered by
`node tests/test_dock_menu.cjs`. The menu opens on press, and each icon owns half
of the gap to its neighbours.

- Open windows: a check marks the focused one, a diamond a minimized one.
- The application's own commands: `Actions` from its desktop entry, media controls
  when it has an MPRIS player, and curated entries for Finder, Settings,
  Calculator and Ardia.
- Options: Keep in Dock, Open at Login, Show Title Bar, Liquid Glass, Show in Finder, Assign To.
  [Show Title Bar](WINDOW-CONTROLS.md#title-bars-for-other-applications) and
  [Liquid Glass](WINDOW-CONTROLS.md#liquid-glass-of-one-application) apply to that application only.
- Show All Windows (Mission Control), Hide or Show, and Quit; Open when closed.

Open at Login applies to applications kept in the Dock. The shell opens them once
per compositor session, recorded by `quickintosh-login-items-*` in
`XDG_RUNTIME_DIR`, and skips those already running.

Only a floating window can be on all desktops, so a tiled one floats while it is
assigned there and tiles again with This Desktop.

## Placement and primary clicks

In **Settings → Desktop & Dock**, adjust icon size and the three spacing values.
The defaults are 8 logical pixels of inner padding, 3 between icons, and 4 to
the screen edge. Resetting spacing leaves icon size and click actions intact.
On a crowded edge the Dock reduces gaps and then shrinks icons to fit.

Select a default click action or choose apps to override it. A normal click
opens an app that is closed. For running apps the macOS default prioritizes
visible windows, then hidden or minimized ones. Minimize and restore minimizes
the focused window, Focus raises a visible window, Restore prefers the last
minimized window, and Cycle visits visible windows in a stable order. New
window requests another launch. Single-instance apps decide how to handle it.
Choosing Use default removes that app's override. Shift-click still launches
another instance when an application command is available.
