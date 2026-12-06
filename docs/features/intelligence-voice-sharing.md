# Voice in calls

Settings → Inteligence → Voice and typing → **Share voice in calls** is off by default.
When enabled and Inteligence is opened, a private audio mix combines its playback
with the currently selected microphone. The default input becomes **Inteligence +
Microphone**; existing recording streams using that microphone are moved to the
mix. Applications with a manually selected input can select this named input.
The assistant itself continues recording the physical microphone to avoid feedback.
Other application playback is excluded. Local voice playback remains audible.

Turning the option off or exiting the popup process restores the previous default
input (unless the user has since chosen another), restores moved streams, and
unloads only the modules created by this helper. The setting persists; virtual
nodes are runtime-only. PulseAudio and PipeWire's PulseAudio compatibility service
provide the routing. No privileged audio configuration is written.

Routing runs in a separate event-driven process, with no helper process
when disabled. Device routing is reconciled on audio stream changes. An unavailable
microphone or unsupported server causes cleanup, rather than changing other audio.

`tools/reviews/intelligence/voice-share-fixture.py` starts a separate PulseAudio
server: it checks an existing call, an assistant recording created after enabling,
foreign playback exclusion, real PCM delivery to the mix, restoration and module
cleanup, repeated enable/disable, manual default changes and unsupported inputs. It never connects to the user's live audio server.
