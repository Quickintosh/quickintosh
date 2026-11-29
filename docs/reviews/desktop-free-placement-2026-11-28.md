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
