# Voice in calls

Settings → Inteligence → Voice and typing → **Share voice in calls** is off by default.
**Microphone** selects the assistant's recording input; **System default** follows
the user's default microphone. Changing it never changes a call's input or the
system default. Device lists exclude sink monitors and temporary sharing devices.

On PipeWire, sharing adds passive audio links from the assistant's output monitor
to existing application capture ports. The original microphone links remain in
place, including DSP inputs such as EasyEffects. No microphone capture stream is
moved to another device. This avoids fighting an application's/session manager's
restored input target. Assistant recording ports and filter nodes are excluded.
Only links tagged with this helper's owner ID are removed during cleanup.
Assistant playback is isolated in a 48 kHz sink and looped to the local output;
other playback is excluded. Helper modules use a 60 ms loopback target.

On native PulseAudio, a per-input mix remains available as a compatibility fallback.
It preserves the actual input selected by each application and restores intercepted
streams on disable, provided they were not manually moved elsewhere.

Sharing creates no permanent audio configuration, never changes default devices,
and has no helper process when disabled. The helper watches audio events rather
than repeatedly rebuilding the graph. Settings persist; links/modules do not.

The private audio fixture exercises both backends and measures PCM received by
raw-input and processed-input application captures. PipeWire checks that original
microphone links remain connected, and `--stress` runs continuous audio for 20 s
while 40 captures connect/disconnect. The native stream-gain fixture checks selected
microphones apply only to the assistant, without repeated routing loops.

These tests cover local routing, not remote Discord recipient audio processing.
See [measurements](../benchmarks/intelligence-call-voice-routing.json).

## Computer listening

**Listen to computer audio** is off by default, directly below call sharing. On
PipeWire it links external application playback ports to the assistant capture
ports, keeping its microphone connected. Assistant playback and internal filter
nodes are excluded to prevent self-feedback. The two switches are independent.
Capture processing (echo cancellation, noise suppression, automatic gain) is
turned off while computer listening is enabled so it does not suppress the added
audio, and restored when disabled. Changes apply to the live microphone track.

PipeWire sharing now also preserves native local playback: it connects the
assistant playback ports directly to call captures and creates no local output
loopback/null sink. Mono fallback selects one channel per playback node rather
than summing correlated stereo channels twice. This removes the additional clock
and resampling path from headphone playback; upstream voice/network artifacts
are not something local routing can guarantee to eliminate.
