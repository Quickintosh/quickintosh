# Dock icon menu

A secondary click (or Control-click) on a Dock icon opens `dock/DockMenu.qml`.
`dock/DockMenuModel.js` decides what it lists; it is pure data and is covered by
`node tests/test_dock_menu.cjs`. The menu opens on press, and each icon owns half
of the gap to its neighbours.

- Open windows: a check marks the focused one, a diamond a minimized one.
- The application's own commands: `Actions` from its desktop entry, media controls
  when it has an MPRIS player, and curated entries for Finder, Settings,
  Calculator and Ardia.
- Options: Keep in Dock, Open at Login, Show in Finder, Assign To.
- Show All Windows (Mission Control), Hide or Show, and Quit; Open when closed.

Open at Login applies to applications kept in the Dock. The shell opens them once
per compositor session, recorded by `quickintosh-login-items-*` in
`XDG_RUNTIME_DIR`, and skips those already running.

Only a floating window can be on all desktops, so a tiled one floats while it is
assigned there and tiles again with This Desktop.
