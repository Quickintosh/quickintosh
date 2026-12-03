# Status menu fade and default browser shortcut

The status menu's `#34ffffff` fill has approximately 0.204 alpha. The previous
0.18 contour threshold admitted the glass only near the end of its 160 ms fade,
so the menu content appeared before its material. The menu now supplies a blur
region for its rounded body, with a low alpha threshold and coverage ramp. Native
sampling uses that region; the ordinary shadow remains outside the glass shape.
Custom menu profiles retain this mask policy. Opening duration is unchanged.

Validation used an independent headless Sway/Hyprland session, the actual
StatusSubMenuWindow and VolumePanel, and the pinned plugin ABI. Recorded before
and after sequences at 60 fps, inspected early fade frames, and exercised 12
rapid close/reopen cycles. No QML load or compositor configuration errors.
PipeWire was intentionally unavailable in the isolated session. This verifies
material transitions, not audio device switching or a guarantee of display FPS.

The active host configuration still contained the old stock Zen binding despite
the canonical configuration using the default-browser resolver. The session
installer and lifecycle router now migrate only that obsolete stock binding.
Custom actions remain intact. Repair is idempotent and does not poll. The browser
resolver reads the configured desktop entry on each invocation.

Checks: 11 native glass policy tests, 3 menu registry tests, 2 browser migration
tests, and 32 router tests passed. Incremental plugin compilation and patch
application check passed. Installed session reports matching plugin ABI, active
window/layer hooks, ready shaders, and no Hyprland configuration errors. Super+H
is registered as Default browser; the configured browser is Ardia.
