# Voice startup, hover focus and glass padding — 4 December 2026

The user's screenshot exposed a voice handshake stuck in Connecting, a popup
closed by pointer-follow-focus, and a pale fill plus a clipped glass margin.

The real account model list succeeds and includes `gpt-5.6-luna`. A minimal text
request returned HTTP429. A synthetic-microphone private UI check against the
actual signed-in backend proved that app-server initialize, thread/start and
thread/realtime/start succeed, but the server then emits `thread/realtime/error`
with a usage-limit message, before any SDP arrives. At that time the upstream
message indicated retry after 02:06. No account identifier/token is included here.

The SDK previously emitted a generic error and continued waiting for SDP. It now
rejects pending startup on that notification, preserves safe quota/auth codes,
and cancels backend startup if the client disconnects. A real follow-up showed
the usage-limit message in the UI instead of Connecting. The frontend also has
an 18-second total connection watchdog for other stalls. A limit imposed by the
account cannot be bypassed or claimed as a successful live conversation.

Focus loss alone no longer closes the popup: Hyprland's follow-mouse setting
makes that unsuitable for a voice conversation. Escape and a repeated shortcut
close it. Switching modes remains available. The isolated compositor test moves
the pointer to another application and verifies the popup remains alive.

The voice bar no longer has the pale blue fill; its native HyprGlass remains.
Vertical transparent padding increased from 3 to 6 px; the idle layer now measures
350×52 while the visible composer remains 344×40. Content resizes retain the
same padding. Compositor captures confirm the new material and bottom margin.

![Before and after](media/inteligence-stability-20261204/comparison.png)

Tests include a real child-process JSON-RPC handshake emitting a quota rejection
before SDP, not just a mocked public UI status. The real browser SDK still
connects to a local WebRTC peer with synthetic media and releases all tracks
when switching to text. Physical microphone configuration was inspected without
recording: default USB input available, unmuted, volume80%. That alone does not
establish a successful live ChatGPT conversation.

Final packaged-source review passed with the actual shipping Qt/LayerShellQt
helper and matching compositor/plugin. DOM state confirmed the voice label is
Talk to Inteligence, the input is hidden, and its local WebRTC peer is connected.
The 350×52 RGBA capture has completely transparent last three pixel rows, proving
that the contour does not reach the buffer's lower edge. Real pointer motion and
application focus change kept the popup alive; Escape closed it. The floating
window reopening regression remained 800×560.

Twelve Node test groups and four glass migration tests passed. Shell-only package:
`/nix/store/dw7xnikc3radhg4823dg0rnyyiysgam1-quickintosh`. Eight packaged production
sources match the checkout byte for byte. No Hyprland binary was rebuilt.
