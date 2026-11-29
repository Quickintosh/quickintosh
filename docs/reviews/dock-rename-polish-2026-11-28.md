# Desktop rename and Dock drag polish

Desktop rename now uses an opaque theme-adaptive field, centered text, blue selection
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


## Downloads regression correction

The first runtime deployment incorrectly replaced the fully integrated Dock
surface with raw source. An overly broad command lookup selected `hyprctl` from
the cursor recovery process as the Python interpreter. This prevented the Dock
backend from reading files and left the folder-opening request pending. It also
lost already-integrated live-glass and performance transforms.

Restore the previous integrated runtime component, then apply only the new app
spring DropArea and the two removed drop plates. Never copy the raw surface over
an integrated review root or infer a backend interpreter from the first command
in a component. Packaged builds retain their normal transformation pipeline.

The isolated test now creates a Downloads folder containing fixture.txt, waits
for the real worker, opens the real Dock stack, checks pending=false/opened=true,
and verifies both file listing and folder preview contents. This covers the
failure that the earlier load-only check missed.

Tooltip rounding increased to a capsule-like 13 px on the 30 px bottom bubble;
side arrows use 9 px corners to keep the arrow and corner segments from crossing.
Rename colors follow light/dark appearance. The located visual dark Finder
reference is older than Tahoe, so exact Tahoe screenshot parity is not claimed:
https://candid.technology/how-to-rename-a-file-on-mac/
