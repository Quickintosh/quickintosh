# Tahoe switcher foreground

The window switcher is `shell/src/ui/switcher/WindowSwitcher.qml`.

Visual reference: macOS Tahoe Terminal/Finder/System Settings switcher screenshot
https://macos-tahoe.com/images/blog/macos-tahoe-electron-apps-performance-vscode-slack-discord-fix-2025/macos-tahoe-app-switcher.png

Behavior reference: Apple's Tahoe employee guide documents Command+Tab,
holding the modifier and cycling applications with Tab/arrows:
https://www.apple.com/business/enterprise/docs/resources/Mac_Employee_Starter_Guide.pdf

Foreground geometry: 116 logical-pixel cells, 108 logical-pixel image bounds (about 93 pixels of
visible artwork with the installed icon theme), 20-pixel
top inset, 24-pixel horizontal panel insets. The selection outline uses 5-pixel
insets and 28-pixel corners. The selected app caption appears under its icon,
SF Pro Text 13 DemiBold, without a window-count suffix. Cells shrink together
when many apps must fit the monitor. Icon textures follow output device-pixel
ratio instead of a hard-coded 128-pixel buffer.

These dimensions are inferred from the supplied Tahoe screenshot at its display
scale, not an Apple-published exact component specification. Existing Linux app
icons remain the user's installed theme. Pixel-identical macOS font rasterization
or icon assets are not claimed.

Moving the pointer over an icon selects it and a click switches to it, with Command or Alt still
held. A pointer that merely rests where the panel opens selects nothing.

Entries, order and focus are decided in `shell/src/shell.qml`. Every window has its own entry. When
an app has several, the caption shows the window title. No polling is added.

`tests/check_tahoe_switcher_ui.py` exercises the actual component in private nested
Hyprland with deterministic app entries: 1, 3, 12 and 40 applications, next/previous
wraparound, captions, cancellation and commit. It captures the three-app state
outside the repository. The test does not activate real user applications.
