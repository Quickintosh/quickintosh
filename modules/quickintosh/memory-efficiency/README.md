# Backdrop replica memory

Applied after all other source integrators in `modules/rice.nix`.

Each QML glass backdrop previously retained an entire copy of the desktop file
and widget tree, plus its ScreencopyView delegates, indefinitely. Hiding the
backdrop does not destroy these objects. This pass changes only those internal
replicas:

- omit desktop file cells wholly outside the framebuffer, with a conservative
  16 px margin and the configured icon extent;
- do not instantiate replicas until a backdrop actually needs them;
- retain replicas once prepared, including the existing ScreencopyView lifecycle;
- keep prepared controls, shader graphs, image-cache policy, live-video relay,
  quality, blur, refraction, animation durations and user preferences unchanged.

A new capture delegate still participates in the existing `captureSettled`
readiness check. The prepared framebuffer remains owned by its original Qt
window. Do not share QQuickItem textures across QQuickWindows.

The private-compositor tests `tests/check_memory_replicas_ui.py` and
`tests/check_memory_panels_ui.py` require `QI_PRIVATE_MEMORY_TEST=1`,
`QI_TEST_QS`, `QI_MEMORY_BASE`, `QI_MEMORY_CANDIDATE`, `QI_MEMORY_OUTPUT`, and a
private Wayland/Hyprland environment with the matching Qt imports and the
matching `quickintosh-capture-guard` plugin loaded. The tests
create temporary HOME/config/state directories and use a nonexistent user bus.
The replica test uses synthetic files and compares all RGB and alpha pixels,
including the first captured frame after reopening. It also verifies
that prepared replicas remain resident for immediate reopening. The panel test
cycles real panel and Island routes, checking IPC responsiveness and recording
RSS/PSS/swap and frame statistics. Never run these on the user's compositor.

Memory measurements must include swap; a lower RSS alone can mean pages moved
to swap. A shell restart also clears accumulated memory independently of this
change. Compare repeated equivalent workloads before attributing a live-session
reduction exclusively to this optimization.

The prototype that released captures after 2.5 seconds was rejected after a
slow panel operation in the full-shell test. It is not included in this pass.
