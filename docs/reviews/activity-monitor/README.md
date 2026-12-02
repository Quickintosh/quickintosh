# Native Activity Monitor

Reference screenshot: https://cdn.cleanmymac.com/blog_articles/November2025/Activity%20Monitor%20in%20macOS%20Tahoe.png
Behavior: https://support.apple.com/guide/activity-monitor/view-information-about-processes-actmntr1001/mac

SST-Monitor (Cooperiano/sst-monitor) was indexed, but Git clone returned repository not found. No source was copied.

Native PySide6 application with asynchronous psutil sampling, sortable/filterable process table, CPU/Memory/Energy/Disk/Network tabs, process inspector, confirmed Quit/Force Quit, PID-reuse and ownership protections, single instance, pause and update-frequency controls.

Apple-only counters are unavailable rather than simulated. Per-process energy/GPU/network and idle wakeups are not yet implemented; only CPU has a history graph. The interface is Tahoe-inspired and is not certified pixel-identical. Captures use real processes, so their content varies.

Tests: offscreen rendering of all five tabs; backend real counters, PID reuse, self protection, child termination; UI filter/sort/tab switching. No test windows are displayed in the user's session.

Final revision also records relative-rate disk/network and physical-memory-used histories (not Apple's Memory Pressure metric). Sampling runs in a background Qt thread and stops when minimized. Existing desktop icons are used by the launcher; no Apple binaries or SST sources are bundled.
