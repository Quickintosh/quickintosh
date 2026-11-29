# Desktop placement and notification hover cleanup

Desktop right-click menu now includes Snap to Grid (enabled by default). Turning
it off allows arbitrary icon/folder coordinates, preserving multi-selection
relative positions. Coordinates use fractional col/row in the existing saved
format; rename and persistence continue to work. Restored positions are clamped
to the usable desktop on output-size changes. Re-enabling snapping rounds the
saved positions for display without mutating the persistent adapter during its
change signal. The right stage margin is reduced from 16 to 4 logical pixels;
the existing inner padding keeps icon labels clear of the screen edge.

The isolated full-QML desktop test verifies fractional free placement, persistence,
integer snapped placement and menu availability using temporary Desktop files.
No user files/preferences are used. Artifacts: desktop-placement-20261128.

Notification group clear no longer has a generic Clear All tooltip. The global
clear control keeps its X shape and size on hover rather than changing into a
text pill. Hover feedback remains a subtle color change.

## Group spacing and full display bounds

Free placement now clamps a single translation against the union of the selected
icons. Each member receives exactly the same delta, preserving spacing even when
alternately dragging against opposite screen edges. The grid spans both horizontal
and vertical limits with uniformly distributed steps; no unused remainder is
reserved at the left/bottom. Left and right stage margins are both 4 pixels.
The existing cell sizes and icon appearance remain unchanged.

The isolated full-QML test repeats 40 group moves against opposing boundaries and
checks the original fractional spacing after every move, as well as exact last
column/row reach, persisted free positions and snapped integer coordinates.
Result: DESKTOP_FREE_AND_GRID_OK. Activated using a shell soft reload.
