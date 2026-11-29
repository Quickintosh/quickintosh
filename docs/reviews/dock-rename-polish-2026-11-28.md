# Desktop rename and Dock drag polish

Desktop rename now uses an opaque light field, dark centered text, blue selection
and a thin blue edge. Width follows the filename within the existing icon cell.
The full-cell selection tile is suppressed during editing and desktop file drags.
Dock folder/Trash drop destinations no longer add a rounded rectangular plate;
existing magnification, icon treatment and target behavior remain.

Dock tooltips previously composited a rotated bordered square beneath a translucent
rounded rectangle. Their overlap exposed internal strokes and a dark join. A
single antialiased Shape path now owns both bubble and arrow, with one fill and
one stroke. Label sizing, colors and positioning remain unchanged.

Application tiles accept URI drag hover and use a non-repeating 900 ms spring
activation timer. Exiting or dropping cancels it. A running application's first
window is focused through the existing validated backend, including workspace
selection. Otherwise the existing application activation path is used once.
The application tile never consumes the file drop: the user continues dragging
into the focused application. No permanent polling or extra worker was added.

Validation uses the real desktop and Dock controller in a private nested
compositor, with the normal free/grid placement assertions and QML error checks.
The private environment has no user Discord session; real Discord attachment
acceptance is an application-side action and is not claimed as tested there.
