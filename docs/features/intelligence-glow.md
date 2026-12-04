# Intelligence glow

The screen edge has a short, animated multicolour bloom when Intelligence opens.
Its drifting edge width and the popup's six-second pastel halo were informed by
[SiriGlow.qml and SiriBubble.qml in revo-shell](https://github.com/vzbc/revo-shell/tree/2517424b308f122495812a4d6940a0893d1ac4d8/quickshell/macos/modules/siri).
Only the effect behaviour was adapted; Quickintosh retains its own shader,
window lifecycle, glass surfaces, chat and settings. No reference shaders or
noise textures are redistributed.

The existing edge effect switch controls both effects; intensity also applies
to the popup rim. Screen overlays are input-transparent and destroyed after the
configured duration. The popup animation lives only while the popup is shown;
reduced motion disables its rotation.

Voice startup does not wait for a suspended WebAudio amplification graph.
Native media playback remains available until the graph is running. Discord
menu companions and call integration share the existing debounced, event-driven
repair installer, including client and mod updates. Running clients are never
restarted by repair.
