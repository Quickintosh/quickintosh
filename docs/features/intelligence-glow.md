# Intelligence glow

The screen edge has a short, animated multicolour bloom when Intelligence opens.
Its drifting edge width was informed by
[SiriGlow.qml in revo-shell](https://github.com/vzbc/revo-shell/tree/2517424b308f122495812a4d6940a0893d1ac4d8/quickshell/macos/modules/siri).
Only effect behaviour was adapted. Quickintosh retains its own shader, window
lifecycle, glass surfaces, chat and settings. No reference shaders or noise
textures are redistributed. The popup retains its normal glass border without
a coloured halo.

The edge effect switch, intensity and duration control the screen effect.
Screen overlays are input-transparent and destroyed after the configured duration.

Voice uses the native WebRTC media output with a 0–100% volume control.
An auxiliary WebAudio graph never replaces or mutes that output. Discord
menu companions and call integration share the existing debounced, event-driven
repair installer. Running clients are never restarted by repair.

The glow uses a normal QML property animation rather than `UniformAnimator`.
A crash report on Qt 6.11.2 showed `QQuickUniformAnimatorJob` updating a shader
uniform during render-thread teardown after the temporary glow was opened.
Property animation avoids that render-thread animator lifecycle while retaining
the shader and timing. The isolated stress fixture retriggers it 60 times and
checks that all four input-transparent layers are removed afterwards.
