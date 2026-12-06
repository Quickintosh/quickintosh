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

Voice uses native WebRTC media output. Up to 100%, the media element controls
volume; above 100%, an event-driven PulseAudio-compatible stream controller
boosts only output streams owned by the Inteligence popup. It checks process
ancestry before changing a stream. No WebAudio graph replaces or mutes the
native output, and the watcher stops when the popup is hidden. Discord
menu companions and call integration share the existing debounced, event-driven
repair installer. Running clients are never restarted by repair.

The glow uses a normal QML property animation rather than `UniformAnimator`.
A crash report on Qt 6.11.2 showed `QQuickUniformAnimatorJob` updating a shader
uniform during render-thread teardown after the temporary glow was opened.
Property animation avoids that render-thread animator lifecycle while retaining
the shader and timing. The isolated stress fixture retriggers it 60 times and
checks that the input-transparent overlay is removed afterwards.

The four identical shader strips now share one transient, asynchronously created
overlay per monitor. This avoids creating four native windows/render pipelines
on each opening. Animation expiry starts only after the overlay is constructed,
so asynchronous loading does not shorten its duration. Nothing remains mapped
after expiry.

The isolated before/after benchmark recorded first-show frames of 56.713 ms and
41.955 ms; median warm frames of 9.529 ms and 7.101 ms; and maximum warm frames
of 12.734 ms and 8.573 ms. These are local first-frame measurements, not network
or process-launch guarantees. Raw samples and methodology are in
[`intelligence-glow-single-surface.json`](../benchmarks/intelligence-glow-single-surface.json).
At fixed animation phase 0.3, all 8,294,400 screenshot bytes were identical.
The visual fixture disables the compositor's test-start warning before comparing.
