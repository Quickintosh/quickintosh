# Inteligence

## Connect ChatGPT website voice

Open **Settings → Intelligence & Assistant → ChatGPT Account → Sign In**.
Sign in to your own ChatGPT account in the separate ChatGPT window. It closes
when the connection is saved. This is a new login, independent of the previous
Codex device login; an existing Codex login is not converted into a web session.
Quickintosh never reads another browser's profile, cookies or saved passwords.

The default shortcut (Super+Alt+I) opens voice; the menu-bar item opens text.
The fixed top-right glass popup stays outside the dock and app switcher. Only
repeating the Intelligence shortcut or pressing its menu-bar toggle dismisses it.
Opening Control Center, notifications, menus or Settings, moving focus and Escape
do not dismiss it. Either toggle closes it regardless of the current input mode.
Changing to text inside the popup ends microphone capture.
Typed messages use the same web voice DataChannel (`relay_message`) with audio
output muted and no microphone request, rather than the Codex Responses API.
The website chooses its model; the former Codex model selector is removed.
Choose any of the nine voices in Settings; it applies to the next connection.

## Transport, entitlement and privacy

The protocol is based on [chatgpt-web-voice](https://github.com/dyhhhhhh/chatgpt-web-voice),
reviewed at `9eb61526118d272beeb20ed18c0df071274d73e8`; MIT attribution is under
`modules/quickintosh/intelligence/vendor/chatgpt-web-voice`. WebRTC utilities
come from the separately attributed login-with-chatgpt SDK already vendored.

The active popup exchanges SDP with **`https://chatgpt.com/realtime/wm?dcid=0`**.
Media travels directly over WebRTC; the local service mediates only signaling.
Both voice and typed messages now use this web connection. **There is no automatic
Codex fallback.** No Codex request is made to discover models or answer requests
in this flow. Existing legacy SDK routes remain for compatibility/testing, not
as a fallback for the popup.

This is an **unofficial private web protocol**, not a public API or an entitlement
guarantee. Your signed-in account's ChatGPT voice limits, availability and history
rules apply; Plus is not unlimited. The wire protocol currently requires history
and training to remain enabled in its session payload. Quickintosh does not change
your account-level Data Controls. Conversations may appear in ChatGPT history.
If the web protocol, login or account access changes, an error is shown; no API
billing or Codex usage is silently substituted. Normal TLS verification stays on.
There is no shared account pool, proxy rotation or account failover.

The web login uses its own off-the-record Qt browser profile. Only its own session
access token and expiry are sent to the local service and encrypted using AES-GCM
in `~/.local/state/quickintosh/intelligence/web-account.enc` (`0600`, directory
`0700`). The key remains local beside the existing account store. Settings,
logs and the local popup never receive the saved token. No token belongs in Git,
command-line arguments, screenshots or bug reports. Signing out deletes this
credential and dismisses the popup. Expired/revoked credentials require a new
web login; Quickintosh does not refresh from another browser's credentials.

The local service binds only `127.0.0.1`, checks Host/Origin and requires a random
per-run capability. The popup's HttpOnly cookie authorizes that local UI only.
Closing cancels pending signaling and stops owned microphone tracks. Hidden
WebEngine pages are frozen and retired after the existing 20-second retention
window; there is no persistent background web conversation or login polling.
Settings polls only during an explicitly started login, for at most five minutes.

## Validation

Run the Node transport/security tests including `tests/test_inteligence_web_voice.mjs`.
`tools/reviews/intelligence/check-web-login.py` verifies the real login window's
private profile and local credential handoff with synthetic credentials offline.
`capture-native.py` runs the actual popup and local WebRTC peer under private
headless Sway/Hyprland, a separate HOME/runtime/D-Bus and synthetic microphone.
It verifies text relay, captions, mode changes, limits, focus and microphone stop.

These tests do not establish that an actual account can complete web sign-in,
that the upstream service accepts its token, or that speech quality matches the
website. The account owner must complete the new login and validate a real voice
conversation. Never substitute a mock response as evidence of Plus availability.

## Response rendering and startup

Website citation control markers and private reference IDs are removed before
rendering. Bold text, inline code and HTTP(S) links use safe DOM nodes; generated
HTML remains literal text. Updates are coalesced to one render per animation
frame. Link activation opens the system browser without dismissing the assistant.

Account status and preferences load in parallel. SDP exchange starts when a
usable local ICE candidate exists rather than waiting for all local interfaces.
No-candidate waits and cancellation remain bounded. This removes avoidable local
waiting; a cold WebEngine launch and the remote service still take real time.
There is no continuously connected hidden voice session. The existing 20-second
engine retention/freeze window is unchanged.
