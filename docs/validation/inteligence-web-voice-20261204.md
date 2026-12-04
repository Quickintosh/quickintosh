# Inteligence — ChatGPT web voice, 4 December 2026

Protocol reference: https://github.com/dyhhhhhh/chatgpt-web-voice,
commit `9eb61526118d272beeb20ed18c0df071274d73e8` (MIT).

The popup now selects the single-account `/realtime/wm` transport. Both spoken
and typed conversations use its WebRTC/DataChannel connection, not the Codex
app-server or Responses API. The model is selected by the website service.
Nine voice choices map to the protocol aliases. Website conversation/message
identifiers are carried across mode changes when supplied by upstream; a new
request or dismissal clears them. Settings opens an independent, off-record
ChatGPT login window. The access token is encrypted in the private local store.
No existing browser profile, account pool or cross-account failover is used.

## Automated evidence

- 17 Node cases passed across web voice, legacy compatibility, account recovery,
  security, cancellation and preferences. The web tests verify encryption, file
  mode, origin/capability checks, expiry/revocation, voice aliases, timezone,
  conversation IDs, sanitized upstream errors, text caption patches and that
  web signaling does not invoke the Codex endpoint.
- The actual Python CLI `web-status` is exercised against the isolated service.
  This caught and fixed a dispatcher bug before activation: web status/login
  actions had mistakenly entered the popup close branch.
- Three existing popup IPC tests passed; Python and JavaScript syntax passed.
- The real Qt login window passed an offscreen test with a synthetic token:
  independent off-record profile, no persistent cookies, private local handoff
  and automatic close after saving. It did not visit or sign in to ChatGPT.
- The actual popup was tested in private headless Sway → bundled Hyprland with
  HyprGlass, independent HOME/runtime/D-Bus and synthetic microphone. A real
  local WebRTC peer returned captions after typed relay messages. Text mode
  requested no microphone; voice connected, and its tracks ended on mode change.
  Limit display, fixed layer role/geometry and focus retention passed.
- The packaged real Settings page loaded, showed all nine voices and persisted
  Cove through its production singleton/controller/service. No user settings
  were copied. Existing floating-window restoration remained 800×560.

The local peer is a fixture, not a live Plus response. The tests do **not** prove
that ChatGPT currently accepts the account's new login or SDP, nor that a real
spoken answer is correct. The owner must complete the independent web login and
validate voice/text with their account. This is an unofficial private protocol;
ChatGPT voice limits and account Data Controls still apply. A failed connection
never falls back to Codex or paid API usage.

Reproduce using `tests/test_inteligence_web_voice.mjs` and the scripts documented
in `tools/reviews/intelligence/README.md`. Set `QUICKINTOSH_REVIEW_SETTINGS=1`,
`QUICKINTOSH_REVIEW_PACKAGE` and `QUICKINTOSH_TEST_QS` for the Settings check.
