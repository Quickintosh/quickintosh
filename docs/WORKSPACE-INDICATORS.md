# Workspace indicators

## Menu bar

In **Settings → Menu Bar**, turn off **Show Dynamic Island** and turn on
**Show Workspace Manager**. The independent strip is off by default. Turn off **Show workspace
numbers** for smaller pills that reveal the workspace number on hover. Click
a pill to switch, or scroll over the strip to cycle. The preview in Settings
only changes its own selection.

**Indicator color** follows the menu bar by default. Choose Light, Dark or
Custom color to override it. The preview uses the same color and number
settings as the live strip. Switching modes keeps the last custom color.
The Dynamic Island switch on this page and the switch on the island’s own
page share the same state.

The strip uses the active workspace on each output and the existing overview
order. Only occupied desktops appear alongside the current one. Empty reservations
remain available in Mission Control. Press Super + 1 through 9 to open a desktop,
even if it is empty or does not exist yet. Add Shift to move the focused window
there. Scrolling still cycles through occupied desktops. The active pill and
its neighbors share an animation clock. A new switch starts at their current
widths, including when input arrives before the previous transition ends.
Special workspaces are excluded and named workspaces retain their actual
targets. The strip stays within the available space between the two menu
groups. Both the classic and Rosa islands disable the strip while enabled.
Turning the island off restores the saved preference.

## Compact island workspace indicators

Enable **Settings → Dynamic Island → Workspaces → Show workspace indicators**.
The setting is off by default and saved in the island configuration. It replaces
the previous “Show workspace changes” activity option.

The dots sit to the left of the compact island. White dots represent occupied
normal workspaces and the current workspace, including an empty current one.
Following Noctalia v4.7.7’s hide-unoccupied arrangement, each real workspace
keeps a stable delegate and evenly spaced position in the strip.
They are sorted by their actual workspace IDs: positions never imply consecutive
IDs. For example, dots for workspaces 1, 3 and 9 switch to those exact workspaces.
Special/hidden workspaces are excluded.

The yellow dot represents the named `gaming` workspace used by Super+G. It only
appears when that workspace is occupied or current. The rim and center are separate layers of one generated PNG mask, tinted black
and white/yellow. The center is 5px inactive and 6px active; its surrounding
black layer is always exactly 2px larger in diameter, matching the privacy
indicator’s fixed 1px rim. Outer diameters remain 7px and 8px.
Workspace-change events update the active dot immediately, per monitor. Older
asynchronous monitor snapshots cannot restore the previous selection or keep a
previous empty workspace in the list.

Hover labels reuse the dock’s rounded tooltip surface, with a pointer above
the label and the real workspace number (gaming keeps its translated name).
They render in the window overlay, outside the clipped workspace strip, and
do not take input focus or a native pointer grab.

The selectors fade away during island expansion and return on collapse. A long
list can scroll horizontally and keeps the current workspace in view.

The UI loads generated PNG assets with black rims and shares the existing
GlassTracker workspace/client inventory. It creates no additional poller and
releases its inventory subscription while expanded or disabled.

## Validation

- `lua tests/test_workspace_navigation.lua` checks explicit numeric destinations
  and cycling through occupied desktops on the current monitor.
- `node tests/test_workspace_indicators.cjs`: sparse IDs, deduplication, occupied
  filtering, active empty workspace, conditional gaming and special exclusions.
- `tests/test_workspace_indicators_ui.py`: compiled PNGs and geometry, pointer
  targets, fade/input suppression, default-off and saved preference, Settings and
  Help menu integration in English, Brazilian Portuguese and Spanish, at 100%
  and 200%. It extends the private menu compositor harness; inventory fixtures
  and click interception are confined to a temporary copy.
- A separate private nested Hyprland run exercised the actual compiled Island
  and native dispatcher: occupied workspaces 1/3/9, clicking 9 and named gaming,
  current empty gaming retention, unused gaming removal, expanded disappearance,
  and disabling the loader. No user workspace or focus was changed for testing.

Reference: [Noctalia v4.7.7 workspace widget](https://github.com/noctalia-dev/noctalia-shell/blob/v4.7.7/Modules/Bar/Widgets/Workspace.qml).
Its occupied/current filtering and stable workspace list inform the arrangement;
the custom white/yellow PNG circles and black rims remain the island design.
