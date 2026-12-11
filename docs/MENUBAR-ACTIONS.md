# Menubar action routing

All enabled shortcut items go through MenuActions: retain the original address
and PID, verify the client still exists, restore its focus, verify focus again,
and send the shortcut to that exact client. Missing/reused windows and command
failures produce a localizable error rather than targeting another application.
Letter keysyms are normalized before Hyprland resolution; plus uses equal+Shift.
Kitty-specific action IDs map to its default copy/paste/search/font/fullscreen
bindings without changing user keyboard configuration.

Finder Window > Zoom uses compositor maximization (work area), not fullscreen.
Desktop undo/redo, paste and copy/cut use DesktopFiles' existing file-operation
handlers. Folder locations use platform user directories, and Help opens the
project URLs. Native exported application menus retain their own broker/actions.
Unsupported actions stay disabled in their appropriate desktop/window context.

Validation: backend unit cases, private D-Bus native menu registration/action
routing, actual compiled PopupMenu click matrix for enabled Finder and terminal
items in three languages at 100/200%, and a real Kitty in nested private Hyprland
for zoom/reset, maximize/fullscreen, paste and search. External launch/file menu
side effects in the matrix are test substitutes; destructive host power/session
commands are not executed. Real terminal text selection/copy content is not
asserted, although Copy dispatch is exercised. No host focus/workspace GUI tests.

Control Center buttons intentionally have no lower hover balloons. The optional
KDE Connect launch-error notice is preserved, dismissible and automatically timed.
