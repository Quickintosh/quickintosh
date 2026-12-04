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

## Optional local project harness

Project tools are off by default. Settings → Inteligence now contains the project
folder, web model, command approval policy, MCP definitions, screen/input/audio
permissions, opening glow and local chat management. The popup always accepts
keyboard input; Enter sends through the same audio session, and the microphone
button mutes/enables microphone mode. The extra conversation icon is hidden.

The pinned integration is [codex-chatgpt-web 6.2.1](https://github.com/miuuyy/codex-chatgpt-web),
reviewed at `7e18e5217b468393b84dbd648fb26def90f468f1`. Its production Full mode
requires a ChatGPT developer connector and an OpenAI tunnel runtime credential.
Quickintosh does not create these cloud resources or silently enable developer
mode. Follow **Project connection → Set Up…**:

1. Sign in again with Quickintosh's dedicated ChatGPT login to authorize its own
   browser session for project work. Existing voice-only logins do not have these
   cookies; no external browser profile is imported.
2. Create a tunnel and a runtime key with **Tunnels Read + Use**. Add a ChatGPT
   developer connector named **Codex Quickintosh**, pointing to that tunnel,
   following upstream's Authentication: None setup.
3. Enter the tunnel ID and runtime key in the native setup dialog. The key and
   account cookies are encrypted by the existing local account secret and are
   never passed in process arguments. Choose a project folder and enable tools.
4. Enable individual screen, mouse/keyboard and system-output audio capabilities
   only if desired. MCP servers require an absolute executable path or HTTPS URL.

Requests use only the `chatgpt-web/*` Responses provider. A separate Codex
app-server supplies the tool harness; it does not use the user's existing Codex
configuration, credentials or native model quota. The prebuilt Bun runtime,
Chromium and pinned tunnel-client are packaged through Nix. Browser automation
and the outbound tunnel run only during a task and are terminated afterward.
Manual mode uses workspace-write sandboxing and requests approvals when needed.
Automatic mode stays inside the project sandbox without escalation prompts.
Full control, explicitly selected by the user, uses unrestricted local execution.
Changing away from an active unrestricted turn cancels and resumes it under the
new restricted mode, rather than leaving the previous sandbox in effect. Approval requests appear in the popup
with Allow once / Decline; Stop cancels the active executor.

While project tools are enabled, typed requests and completed voice transcripts
start project tasks; their final results are sent back to the ChatGPT voice
connection to be spoken when Speak responses is enabled. ChatGPT's supported
connected apps/plugins are managed in the same account using the Settings link;
Quickintosh does not invent native equivalents for unavailable cloud integrations.

Desktop observations are **requested snapshots**, limited by the configured
maximum frame rate and resolution, not a continuously streaming remote desktop.
Input, snapshots and bounded audio observations require a task-scoped capability
and either a visible assistant or explicitly enabled background desktop access. Closing the popup stops voice capture; tasks continue until stopped or completed. Background desktop access is separately configurable. System-output audio is mixed with the
microphone only during a visible call and is suppressed while the assistant is
speaking to reduce feedback. Closed calls stop their tracks and audio graph.

History is stored privately in SQLite (WAL, indexed chats/messages, streaming-turn
upserts). Settings supports search, rename, archive/unarchive, resume, export and
confirmed deletion. Views load pages rather than every conversation. Native
threads are resumed from a private per-chat CODEX_HOME and compact at 85% of the
configured context budget. Voice resumes its conversation/parent-message IDs.
Deleting history also deletes its corresponding native rollout directory. History
disabled means native task state is temporary. Context compaction is model-dependent;
no promise of unlimited memory or perfect recall is made.

The opening glow uses four noninteractive shader strips, rather than a full-screen
blur pass, and unloads after its configured duration. This is a user-requested
edge effect inspired by Apple's Intelligence presentation; Apple documents the
full-screen edge glow for iPhone/iPad/CarPlay and a floating Siri presentation on Mac.
It is not claimed as a pixel-identical macOS screen-edge animation.

Live project completion cannot be validated until the owner configures their
actual connector/runtime key. Offline native-provider, permission, history,
media-lifecycle and private compositor tests must not be described as proof of
cloud connector success. Remote authentication and WebRTC setup retain real
network latency; the UI accepts typing before they finish and queues Enter.


### Voice/text control and background tasks

Direct typed commands and recognized user speech share the same local intent
parser (Portuguese, English, Spanish). Examples: “ative o modo controle total”,
“ative aprovação automática”, “modo aprovação manual”, “permitir uma vez”,
“recusar”, “parar”, “desative áudio do computador”, “voz Cove”, and
“pasta do projeto /absolute/path”. These settings commands are not extracted from
assistant output, files or tool results. Ordinary speech during a task steers the
existing turn. Mode changes affect saved settings and active approval handling.

Approval requests are spoken through the same ChatGPT website voice connection
when Speak approval requests is enabled, independently of the general spoken
response setting. A visible request can be accepted/declined by voice, typing or
its buttons. Required MCP form fields still require valid values; auto-approval
does not fabricate answers for connector forms. URL authentication only opens an
HTTPS connection when the user chooses it.

While a task is active, the microphone button becomes a square Stop button.
Closing the panel always leaves the backend task running. Only Stop (or explicit
cancellation, logout, service/session shutdown, or failure) ends it. Hidden voice media is stopped; the renderer freezes and retires
normally. Desktop operations in the background require their separate option;
full-control selection enables screen/input/background desktop capabilities.
There is no continuous capture or model/browser process when no task is running.

The current active task is automatically selected on reopening. Changing project
folders creates a new local conversation when no task is running. Chats are
paged in Settings, native contexts compact automatically at the configured token
threshold, and task/browser/tunnel resources close at completion. The manual
history controls remain optional; ordinary use does not require session cleanup.


### Verified model discovery

Settings discovers account models through the authenticated ChatGPT website
catalog using the assistant's own encrypted login. Offered categories and plan
eligibility filter the pinned upstream `availableChatGptWebModelRoutes`;
`chatGptWebRouteEfforts` and `resolveChatGptWebContextLimits` provide compatible
efforts and context limits. Discovery uses a short-lived HTTP helper, with no
browser, conversation or native Codex credential. Saving a login starts discovery.

The catalog is single-flight and cached for the signed-in account. Refresh is
explicitly available in Settings; an expired cache is checked once when needed.
A failed check keeps diagnostic state rather than replacing the list with guessed models,
Luna or native quota models. Sign-out clears the cache. The selected web model and
reasoning effort apply to project execution; the ordinary website real-time voice
transport continues to use ChatGPT's supported voice service. Commands such as
“modelo chatgpt-web/<available-id>” select an available project model for the next
task. Context and compaction limits are bounded by that model's upstream limits.

The source archive used for discovery is pinned to the same upstream commit as
the runtime, SHA-256
`e6b659810292c78f4b542cbae02814138042739686352049160c374e1c257364`.
The native harness disables the code-mode gateway for routed web models, exposing
the regular tool surface expected by upstream. No native model fallback is enabled.

### Connecting the MCP tunnel on Linux

1. Create a tunnel and a runtime key with Tunnels Read + Use in OpenAI's platform.
2. Save their ID/key under Project connection. The bundled portable tunnel-client
   starts immediately; wait for **MCP tunnel: Ready**. This setup connection runs
   for up to 15 minutes, without a model browser, executor or desktop grant.
3. Choose **Connect ChatGPT…**. In ChatGPT's connector settings, create
   **Codex Quickintosh**, select that tunnel and choose **Authentication: None**.
   A ChatGPT rate-limit response requires waiting; Quickintosh does not retry
   plugin creation or bypass the remote limit.
4. Project tasks reconnect the tunnel when needed and close it at completion.

Linux uses upstream's portable `connectTunnel` / readiness / `stopTunnel`
functions and an isolated tunnel inventory. It does not call upstream's
`tunnel start`, which currently requires macOS launchd. Credentials stay encrypted
at rest; the temporary runtime key file is private and removed during cleanup.
