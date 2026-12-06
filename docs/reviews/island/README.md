# Isolated rendering evidence

These images contain synthetic fixture data, rendered in a private compositor.
They contain no user applications, accounts, screenshots of private windows or
credentials.

![File tray before and after](file-tray-before-after.png)

![PNG glyph catalog](png-catalog.png)

The reference is [Droppy File Tray](https://getdroppy.app/features/file-tray).
The local tray body is 720×260 logical pixels; the reference screenshot's body is
approximately 1050×380 pixels. Their aspect ratios agree within 0.3%. This measures
layout scale, and does not assert pixel identity across platforms or wallpapers.

The native-glass captures include dynamic, glass and black material modes, and
scales 1, 1.25, 1.5 and 2. The real handoff test performed 20 open/close cycles and
reversed unfinished morphs without an uncovered close frame. Provider adapters
use offline contract tests; their real account credentials were not used.

The full goal remains in progress. See [the review status](../../ISLAND_DROPPY_REVIEW.md)
for remaining feature and presentation work.
