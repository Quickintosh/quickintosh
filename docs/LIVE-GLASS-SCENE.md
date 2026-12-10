# Live window backgrounds

The shared client glass renderer must not equate a supported geometry service
with a complete geometry map. When one window is absent from that map, its live
workspace/IPC data decides whether it participates in the backdrop. Explicit
render telemetry and workspace-transition clipping remain authoritative when
present; hidden, closed and unrelated-workspace windows remain excluded.

The `clients` array in the pinned Hyprland 0.57 IPC follows the compositor's
bottom-to-top window list. Capture delegates now follow that order within their
window layer, rather than focus recency: focusing a floating window does not
necessarily raise it. Active-window events request the used inventory immediately;
unused backdrops do not start new capture/inventory polling.

An old ready latch is invalidated when a new visible window still needs a texture.
During that gap the material does not paint a wallpaper-only substitute. The
underlying real scene remains visible until its window captures arrive, then the
existing glass material resumes. The interface's reveal timeout remains bounded
if screencopy fails or is denied. Retained closing-animation textures and native
compositor glass are preserved.

Regression checks run the compiled filtering, ordering, readiness and focus-event
expressions with `QUICKINTOSH_TEST_SHELL_SOURCE=… python3 tests/test_glass_scene_policy.py`.
Visual validation uses a private nested Hyprland, production geometry plugin,
blue wallpaper and overlapping red/green windows. It compares glass pixels with
an exposed part of the actual underlying window, with focus-only changes, raised
windows, and deliberate missing per-window telemetry across Spotlight, Control
Center, notifications, assistant and widget material roles. The nested parent
requires a test-only registry-bind compatibility shim for the pinned Aquamarine;
that shim is not installed in the user's session or included in the shell.
