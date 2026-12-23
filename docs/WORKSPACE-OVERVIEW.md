# Workspace button and overview

The Control Center has a **Workspaces** button. Its circle shows the number of the
current workspace on the focused monitor and follows every switch; the caption
counts that workspace's windows. Named workspaces show their initial, and `gaming`
shows a controller.

The button is optional and is never placed by an installation or update. Add it in
Control Center → **Edit Controls**, or with the switch in **Settings → Control
Center → Tools**. Remove it in either place.

Clicking it opens the overview: a strip of every occupied workspace (plus the
current one, even when empty) above large live previews of one workspace's windows.

| Input | Result |
|---|---|
| Hover a workspace | Previews its windows without switching |
| Click a workspace | Switches to it |
| New Workspace | Opens the lowest unused number |
| Click a window | Focuses it, on any workspace |
| Drag a window to a workspace | Moves it; the overview stays open |
| × or middle click | Closes the window |
| Tab / Shift+Tab | Previews the next or previous workspace |
| Arrows, Enter, Delete | Select, open or close a window |
| 1–9 | Switches to that workspace |
| Escape, empty space | Dismisses, staying on the same workspace |

`quickintosh ipc call workspaces toggle` opens it from a key binding or script.
No shortcut is bound by default.

## Implementation

The window is `shell/src/workspaceoverview/`; its native previews are built from
`modules/quickintosh/workspace-overview/`. Which workspaces exist comes from the island indicators'
`WorkspacePolicy.js`, so both always agree. Windows come from the shared
GlassTracker inventory; the subscription is held only while the overview is open or
the button is on screen. Minimized windows and special workspaces are not listed.

Strip miniatures are single captures reduced through mipmaps. Only the large
previews are live, and all captures end with the overview. Locking closes it.

Actions are dispatched after the layer releases the keyboard. Hyprland otherwise
returns focus to the previous window and undoes them. Dismissal also restores the
workspace: after the last window of a workspace is closed from the overview,
Hyprland would focus a window elsewhere.

## Validation

- `node tests/test_workspace_overview.cjs`: workspace list, free number, labels,
  preview layout, rotated/scaled miniatures, arrow keys and address validation.
- `tests/test_workspace_overview_ui.py`: the compiled Control Center and overview
  on a private nested Hyprland with real windows, pointer and keyboard. It covers
  its absence by default, adding and removing it through Edit Controls and
  Settings, the live number, captured pixels of visible and hidden workspaces, every
  action above except middle click and Delete, locking and three languages.
  Run it with a Python that has Pillow.

Multiple monitors have only been covered by the model test.
