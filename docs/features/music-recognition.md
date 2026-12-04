# Music recognition

Press **Super+Alt+M** while music plays on the current audio output. Quickintosh
captures 12 seconds of system output, identifies the song using ShazamIO, then
removes the private temporary recording. No microphone is opened and nothing
runs in the background after recognition. Repeated presses cannot start parallel
captures. Identification requires internet access and may fail for silence,
unknown music or unavailable upstream services.

With a signed-in Inteligence account, the confirmed title and artist are added to
the active conversation and spoken using the selected voice. This does not start
a project task or grant computer permissions. Without a configured account, the
song's HTTPS Shazam page opens in the default browser.

The shortcut can be changed through Quickintosh's keyboard shortcut settings
under **Recognize music**. Recognition uses ShazamIO 0.9.0 and shazamio-core 2.0.0,
with pinned prebuilt Linux x86_64/aarch64 wheels. Nix packages include the runtime;
other packagers should install `shazamio==0.9.0`, PulseAudio-compatible `pactl` and
`parec` (PipeWire Pulse works), `notify-send`, and `xdg-open`.

Audio samples are processed by the Shazam service; the integration is unofficial.
