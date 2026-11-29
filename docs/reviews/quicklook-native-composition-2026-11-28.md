# Quick Look: native composition

The inverse QML mask used to place a floating Quick Look above the Downloads
layer cut holes into the Downloads card. A client-side BoxGlass also animated
independently of the real window. Both workarounds have been removed.

Quick Look remains a Quickshell FloatingWindow (xdg-toplevel), with compositor
Liquid Glass, normal native decorations, system movement and resizing. The media
readiness gate remains: an image is decoded before mapping the client. QML no
longer scales a second copy of the window/material; Hyprland owns the whole
entrance/exit through the per-window `popin 82%` rule. The client includes thin
inside-edge resize targets so the outside-click shield cannot steal border grabs.

`quickintosh-quicklook-order` is built with the matching Hyprland compiler/dev
headers by `system.build.quickintoshGeometry` and loaded by the shell launcher.
It checks the exact compositor ABI before installing hooks. It defers only the
Quick Look title-matched window, on its monitor, until the end of the Top plane
containing Downloads. Other windows keep their normal order. Workspace-only
renders and isolated window snapshots retain their original paths. End-of-frame
cleanup releases pending window references.

A Quick Look close snapshot moves to the Overlay fadeout plane so Downloads can
return to its ordinary Overlay position immediately without jumping above the
closing preview. Its framebuffer, glass sample and native animation remain
compositor-owned. No per-frame process, screenshot texture or additional QML
framebuffer is introduced. The renderLayer hook belongs to hyprglass and is
intentionally not intercepted a second time. Load this plugin after hyprimate:
when hyprimate already owns the other three boundaries, the plugin chains its
original callbacks and restores them on unload. Do not hot-unload hyprimate while
this dependent plugin is loaded; unload quickintosh-quicklook-order first.

The backend explicitly raises the addressed native preview after focusing it;
keyboard focus alone does not guarantee correct pointer hit-testing over another
floating client.

## Verification

`tests/check_quicklook_first_frame_ui.py` runs only in a private nested compositor
(runtime under `/tmp`, private HOME and disconnected session bus). It requires
`QI_QUICKLOOK_SOURCE`, `QI_QUICKLOOK_OUTPUT`, `QI_TEST_QS` and `QI_PRIVATE_POINTER`.
The pointer binary is compiled from `tests/fixtures/private_pointer.c` with the
wlr virtual-pointer protocol; it refuses the real desktop runtime.

The validated fixture loads the capture guard, native hyprglass, hyprimate and
the new order plugin together. Physical input devices on the private compositor
are disabled so host input cannot interfere with virtual-pointer assertions.
It checks PNG (cold/repeated), large JPEG, GIF and video; focus and media readiness;
Downloads' Top placement during preview; native move/resize through pointer input;
close/reopen during compositor departure; and the desktop-origin preview path.
`hyprctl quickintosh:quicklook-order` exposes draw/snapshot counters for diagnosis.

The software nested compositor verifies behavior and composition, not the physical
monitor's frame timing. Private screenshots/logs stay outside the repository.

Final isolated result: `STACK_PERSISTENCE_AND_FOCUS_OK`, 367 deferred draws and
9 native close snapshots, with actual pointer movement and edge resize checked.
The active user session accepted the chained plugin. Its shell soft reload
completed with an empty error field; native hyprglass reported ABI match,
active window/layer effects and ready shaders. No compositor restart was needed.
