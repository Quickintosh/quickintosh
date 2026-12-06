# Voice in calls

Settings → Inteligence → Voice and typing → **Share voice in calls** is off by default.
When enabled and Inteligence is opened, an internal interceptor combines its playback
with the selected microphone, then routes existing and newly created microphone
capture streams through that mix. **The default input device is never changed.**
Calls keep their microphone selection; the assistant itself remains on the physical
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
