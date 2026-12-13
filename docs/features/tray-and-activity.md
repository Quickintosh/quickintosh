# Tray contrast and App Activity

Tray symbols are analyzed only when their source changes. Predominantly neutral
symbols with a compact colored corner badge remain adaptive. Recoloring preserves
colored pixels and the original alpha coverage; it never dilates or scales the
symbol. Tray sources and tint layers use the final device pixel size. Requesting a
larger bitmap makes the StatusNotifier provider upscale a small raster and
then the scene downscale it again, blurring fine holes and strokes.

Native light symbols bypass the tint layer on a light foreground, and
native dark symbols bypass it on a dark foreground. Fully colored artwork is kept.

Activity categories use the installed desktop entry's semantic categories,
including aliases and Steam games. A manual category always takes precedence.
Generic Network/Utility categories remain Other because they do not establish
whether the user is communicating, working or playing. Existing history is
classified at query time; no recording needs to be rewritten.

Day, week and month reports are fetched together for an anchor date and app filter.
The page caches up to 36 scoped reports, accepts completed requests even after
navigation, and keeps the last graph visible during an uncached date request.
Periodic refresh and privacy changes refresh the reports. Application metadata is
reused by the backend worker instead of reconstructing the catalog per request.

Validation (isolated compositor only):

- `capture-native.py` with `QUICKINTOSH_REVIEW_TRAY_MATERIAL=1`: real GPU output,
  original/adaptive pixel comparison, badge color and alpha coverage checks.
- `QUICKINTOSH_REVIEW_ACTIVITY_PERIOD=1`: production Settings page and backend,
  repeated day/week/month switches, previous/current date, totals and cache checks.
- `tests/test_activity_details.py`: accounting, categories, overrides, percentages,
  idle time, boundaries, privacy and existing history.

Activity application icons use the shared application material resolver even for
absolute icon paths. They decode at 128px and use mipmap filtering when displayed
at 30px, following the Dock rendering pipeline instead of enlarging small images.
