# Native Activity Monitor

Reference screenshot: https://cdn.cleanmymac.com/blog_articles/November2025/Activity%20Monitor%20in%20macOS%20Tahoe.png
Behavior: https://support.apple.com/guide/activity-monitor/view-information-about-processes-actmntr1001/mac

SST-Monitor (Cooperiano/sst-monitor) was indexed, but Git clone returned repository not found. No source was copied.

Native PySide6 application with asynchronous psutil sampling, sortable/filterable process table, CPU/Memory/Energy/Disk/Network tabs, process inspector, confirmed Quit/Force Quit, PID-reuse and ownership protections, single instance, pause and update-frequency controls.

Apple-only counters are unavailable rather than simulated. Per-process energy/GPU/network and idle wakeups are not yet implemented; CPU, memory used, disk and network have history graphs. The interface is Tahoe-inspired and is not certified pixel-identical. Captures use real processes, so their content varies.

Tests: offscreen rendering of all five tabs; backend real counters, PID reuse, self protection, child termination; UI filter/sort/tab switching. No test windows are displayed in the user's session.

Final revision also records relative-rate disk/network and physical-memory-used histories (not Apple's Memory Pressure metric). Sampling runs in a background Qt thread and stops when minimized. Existing desktop icons are used by the launcher; no Apple binaries or SST sources are bundled.

## Native theme and layout revision

The app now watches `XDG_CONFIG_HOME/quickintosh/shell-config.json` via QFileSystemWatcher. `appearance.mode`, `accentOverride`/`accentColor` and custom text highlight colors update the live Qt palette and native controls. Parent-directory watching handles atomic file replacement; malformed intermediate JSON retains the last valid theme. Light accents use dark selected text for contrast. No polling or session configuration changes are needed.

Toolbar geometry is now 57 px, rows 24 px, the default window 1102 × 528, and the summary 594 × 94. Segmented controls, row name inset, PID visibility, summary separators and popup/button geometry have been corrected. Narrow windows shrink toolbar segments and hide the secondary app title without clipping input controls. A native inspector replaces the generic message box; its tabs include memory, statistics and accessible open files. Unavailable data remains explicit.

Run `tests/capture_activity_monitor.py` with the bundled Python to reproduce both themes, five views, selection, empty search, compact layout, inspector and quit confirmation. It creates a temporary HOME/config/runtime and uses Qt offscreen. `tests/compare_activity_monitor.py REFERENCE.png` rebuilds the side-by-side comparisons using the linked reference image. Comparisons show actual Linux data; the Tahoe reference covers the CPU view and does not prove equivalence for unreferenced dialogs or tabs.

Validation for the theme revision: five automated tests passed, including atomic live theme switching, malformed JSON recovery, highlight palettes, real counters, PID safety, search/sort and cancelling termination. The final Nix executable was rendered offscreen after installation. The existing Ctrl+Shift+Escape binding resolves through the persistent activity-monitor GC root.

## Traffic-light hover

The title buttons reuse the already bundled MacTahoe GTK title-button PNGs at their intended 2× scale (16 px control, approximately 14 px colored circle). Each button owns its enter/leave state: close, minimize and maximize symbols are visible only on the individual hovered control. No shared group-hover flag is used. The Nix launcher supplies `QUICKINTOSH_TRAFFIC_ASSETS` from the pinned theme dependency. `tests/test_activity_traffic_buttons.py` verifies hover exclusivity and clears the state on exit; `tests/capture_activity_traffic.py` reproduces `traffic-hover.png` offscreen using that asset directory.
