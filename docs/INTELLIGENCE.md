# Inteligence

Open **Settings → Intelligence & Assistant → ChatGPT Account → Sign In**.
The system browser opens OpenAI's device sign-in page. Enter the code displayed
in Settings and authorize your own account. Quickintosh does not read the
credentials of an existing ChatGPT browser profile or Codex installation.
Signing in selects the ChatGPT provider; other configured providers remain.

The existing Intelligence shortcut (Super+Alt+I by default) opens voice mode.
Clicking Intelligence in the menu bar opens text. The surface is a fixed top-right Wayland layer popup, outside the app switcher
and dock. Moving the pointer or changing focus does not close a voice request.
Escape or repeating the same shortcut closes it; changing the shortcut mode
switches between text and voice. Switch between speaking and typing without leaving it; switching
to text stops microphone capture and keeps transcriptions in the conversation.
The microphone runs only while a voice connection is active. Escape or Close
ends the conversation's voice connection. Text responses stream into the panel. Native glass contours have 6 px of
transparent vertical padding so the bottom effect is not clipped. Voice uses
a neutral translucent fill instead of a pale blue layer.

A voice handshake is bounded to 18 seconds. Upstream quota/auth failures before
the SDP answer now cancel that wait immediately; they are not silently ignored.
Closing during startup also closes the pending backend session.

Choose an account-provided conversation model in Settings. Internal review/reserve
models are excluded; there is no native model dropdown in the assistant. Model names are
discovered from the signed-in account instead of assuming a paid-plan model.
Sign Out removes the saved login session and closes its server-side voice call.
The local provider preference is watched across Settings and the main shell,
so selecting ChatGPT does not require restarting the desktop.

## Subscription transport and limits

This uses [opencoredev/login-with-chatgpt](https://github.com/opencoredev/login-with-chatgpt),
pinned with MIT license/provenance under `modules/quickintosh/intelligence/vendor`.
It uses the user's own subscription authentication, not an API key. A Plus
subscription is not a general OpenAI API credential. Account entitlements,
limits and upstream availability still apply. Access-token revocation triggers
one shared refresh attempt. A rejected refresh is persisted as an expired login
until a new sign-in succeeds. Network failures do not delete the account.
The `supported_in_api` model flag does not exclude subscription models; it
refers to API access, not this account transport.

The SDK's voice bridge is explicitly **experimental**, using private desktop
protocols. It runs the bundled Codex app-server in a separate temporary
`CODEX_HOME`, with credentials belonging only to the account connected here.
It does not reuse the developer's Codex configuration. No arbitrary Quickintosh
system tools are exposed in this initial integration, and the SDK configures
its delegated execution sandbox read-only. This is conversation/voice support,
not a claim to reproduce every privileged Siri integration with Apple apps.

The normal public Realtime API and ChatGPT web-session cookies are not silently
substituted when this private transport is unavailable. A failed voice call is
shown clearly and text remains available. Real account login and a live voice
conversation must be checked by the account owner; mock tests cannot establish
paid-account entitlement or upstream voice availability.

## Local isolation

- The service starts on demand, binds only `127.0.0.1` on an allocated port and
  requires a per-run capability. Host and Origin are checked, including on login.
- OAuth tokens remain on the backend. The SDK encrypts persisted tokens with
  AES-GCM. State directory is private, files use `0600`; its key remains local.
- The native WebEngine view has an off-the-record profile. Its HttpOnly cookie
  grants local UI access, not OAuth-token access. Chromium's sandbox stays on.
- Only microphone permission from the local authenticated UI is accepted;
  camera and other feature requests are denied. Output is rendered as text,
  not executable HTML. Remote navigation is denied in the embedded view.
- Conversations and voice transcripts are held in bounded session memory, not
  written to the Quickintosh activity database. Ordinary service errors do not
  include credentials or raw upstream payloads in the interface.
- No service is started merely to draw the menu bar. Login polling runs only
  during a pending sign-in. UI sizing is event-driven and coalesced per frame.

State: `$XDG_STATE_HOME/quickintosh/intelligence` (default
`~/.local/state/quickintosh/intelligence`). Runtime descriptor/log/window socket:
`$XDG_RUNTIME_DIR/quickintosh-intelligence`. Do not publish either directory.

## Reference and validation

The voice-versus-typing interaction follows Apple's
[Mac Employee Starter Guide for macOS Tahoe](https://www.apple.com/business/enterprise/docs/resources/Mac_Employee_Starter_Guide.pdf),
page 13, and [Siri guidance](https://support.apple.com/en-gb/guide/mac-help/mchl0f933212/mac).
The assistant now follows the actual Tahoe Siri layout: a 344 × 40 px pill at
the top right, 14 px text, a 16 px identity icon, and a separate response card
7 px below the bar. Voice opens from the shortcut; the menu opens typing.
A microphone control switches modes and typing closes the active voice session.
The label is **Inteligence**, without a product prefix. The surface now uses
Qt Quick and LayerShellQt, with the shell’s native HyprGlass contour effect,
rather than an ordinary WebEngine application window with a pale fill.

The visual reference is the [macOS 26 Tahoe Siri walkthrough](https://mcmw.abilitynet.org.uk/how-to-use-siri-the-digital-assistant-in-macos-26-tahoe),
including its actual voice, typing and response screenshots. This reproduces
the measured layout, not Apple’s proprietary renderer or privileged actions.
See [the original Tahoe layout comparison](validation/inteligence-tahoe-20261204.md)
and [the subsequent native popup/authentication correction](validation/inteligence-popup-20261204.md).

See [validation and isolated screenshots](validation/activity-intelligence-20261203.md).

## Popup resource lifecycle

The popup hides immediately on dismiss, then cleans up audio/network resources.
Its off-the-record WebEngine page is frozen while hidden and reused for up to
20 seconds; afterwards its process exits. No engine is preloaded at login.
Warm shortcut commands use the shell's Unix socket, not another Qt process.
Control Center, notification/status menus and desktop context menus share
exclusive ownership with the assistant. See
[measurements and functional checks](validation/inteligence-efficiency-20261204.md).

### Voice transport and voice selection (4 December 2026)

The native popup uses the SDK's Codex app-server realtime transport. It shares
Codex entitlement/usage limits; it is not ChatGPT website Voice. The SDK's web
transport requires a different web-session credential, which this application
does not collect or import. A ChatGPT OAuth login does not supply that credential.
Official API voice integration requires separately configured API access/billing.

Account Settings now exposes the existing transport's nine allowed voices.
Preferences persist server-side, preserve model selection, and apply on the next
voice connection. English, Portuguese and Spanish descriptions identify the actual
transport and quota. Conversation instructions now provide a fresh local clock
and timezone for both text and voice, prohibit empty promises of future actions,
and explicitly identify unavailable browsing/system tools. This improves context;
it does not establish parity with ChatGPT website tools or answer quality.

Validation: 13 isolated Node test cases passed, including preference persistence,
invalid voice rejection, clock context, transport/authentication and cancellation.
Python syntax checks passed. Native GUI review uses private headless compositor,
a local WebRTC peer and synthetic microphone; it does not validate a live account's
spoken answer quality. See tools/reviews/intelligence for reproduction.
