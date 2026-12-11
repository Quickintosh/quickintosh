# Appearance panel and workspace transactions

The Control Center appearance panel contains Light and Dark, with a PNG sun,
moon, back chevron and selected check. It stays open after choosing an option;
Back and Escape return to the Control Center. Its content determines the panel
height, including translated labels. This replaces only the old quick picker;
the glass material and compositor blur settings remain available elsewhere.

Choosing an appearance turns off the scheduled appearance and saves the global
mode. A mode change also sets the menu bar's black/white tint and automatic
foreground, with at least 65% tint opacity. Customizing the bar afterward still
works; ordinary same-mode service calls don't overwrite those edits. An explicit
panel choice reapplies its bar palette even when that mode is already selected,
using the optional `Theme.setMode(mode, resetBar)` argument (default false).
Existing light/dark installations without an enabled custom bar background use
the corresponding black/white bar default. Glass mode is not migrated on load.

Workspace indicators publish selection and occupied workspaces together.
GlassTracker tags each client query with the workspace-event epoch at its start;
an obsolete response cannot replace the selector inventory. A stale completion
requests one fresh query through the existing process queue and settle timer.
The renderer keeps its existing client snapshots. There is no new polling timer;
identical client inventories don't republish the selector state.

`tests/test_appearance_workspaces_ui.py` runs the compiled panel and complete
Control Center in private headless Sway. It checks three languages, both modes,
four scales, PNG readiness, text fit, palette, selection, navigation, persistence,
and native Escape. Delayed real subprocess responses reproduce old client lists
arriving after newer workspace events; per-frame checks require one dot, constant
width and full opacity when the only window moves with the current workspace.
It also checks moving a window without following it, retaining the empty current
workspace and displaying the occupied destination without intermediate IDs.

The frame test injects Hyprland event data into the production selector while
using the production query collector. It does not send shortcuts to the user's
session or claim hardware/GPU/glass validation on a different compositor. Existing
policy tests cover sparse IDs, gaming, special workspaces and multiple outputs.
The back PNG reuses the reviewed generated chevron; code only loads, tints and
rotates it. Sun, moon and check use the normalized control-gallery PNG assets.
