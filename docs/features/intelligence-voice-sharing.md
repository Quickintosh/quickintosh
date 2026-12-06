# Voice in calls

Settings → Inteligence → Voice and typing → **Share voice in calls** is off by default.
When enabled and Inteligence is opened, an internal interceptor combines its playback
with the actual input selected by each application (including processed microphones),
then routes existing and newly created microphone
capture streams through that mix. **The default input device is never changed.**
Each input has its own mix; a call using a processed input is not switched to the
physical microphone. Calls keep their microphone selection; the assistant itself remains on the physical
input to avoid feedback. Other application playback is excluded. Local assistant
playback remains audible. This routes audio streams rather than replacing the
physical microphone or writing any global device preference.

Turning the option off or exiting the popup process restores intercepted streams
that are still using the mix, and unloads only modules created by the helper. A
manual stream/device change made in the meantime is preserved. The setting persists;
virtual nodes are runtime-only. PulseAudio and PipeWire's PulseAudio compatibility
service provide the routing. No privileged audio configuration is written.

Routing runs in a separate event-driven process, with no helper process when disabled.
An unavailable microphone or unsupported server causes cleanup.

`tools/reviews/intelligence/voice-share-fixture.py` starts a private PulseAudio server
and checks existing/new calls, assistant microphone isolation, foreign playback
exclusion, real PCM delivery, repeated enable/disable, preservation of the default
input, manual changes and cleanup. It never connects to the user's live audio server.

Validation measures PCM received by both raw-input and processed-input calls on
private PulseAudio and PipeWire servers. It also verifies the assistant microphone
does not receive its own output, foreign playback is excluded, new calls work,
manual input changes survive and every created module is removed on disable.
See [recorded measurements](../benchmarks/intelligence-call-voice-routing.json).

Stability: the mix uses 48 kHz nodes and a 60 ms loopback target. A capture
removed between enumeration and routing is ignored without destroying the graph.
Run the private PipeWire fixture with `--pipewire --stress` to check 20 seconds
of continuous received audio during 40 capture reconnects, counting 100 ms gaps.
