# Activity, application identity and Intelligence validation

## Activity and identity

The Activity page read whichever `activity-details` reply arrived last, then
replaced it with `{}` if its date/app/period differed. Settings' generic refresh
also replayed queries without their arguments. Retaining the last accepted
report per scope and retaining query arguments prevents those empty-page flips.
The cache is bounded to twelve scopes.

Application labels/icons now share one installed-application catalog across the
Dock, menu bar and Activity backend. It resolves desktop IDs, executable aliases,
StartupWMClass, Flatpak IDs and Steam launch IDs. Installed Steam manifests cover
games without an exported desktop entry. Steam icons resolve to installed image
files. Process disappearance does not prevent class-based matching. Own utility
windows carry a utility role and do not become Dock applications. Failed icon
loads have a fallback and retry when the candidate changes.

No Brawlhalla-specific name fix is used: tests use unrelated Steam IDs. A
read-only check on this host resolved `steam_app_291550` to Brawlhalla and its
installed 64px icon.

- Twelve catalog/process-identity tests passed.
- Ten activity-store tests passed (overlap, inactivity, privacy, retention,
  export, calendar boundaries and bounded reports).
- Actual ActivityPage loaded in a private compositor with sample data. It kept
  the visible 7200-second report after a deliberately mismatched reply, switched
  day/week correctly, and retained the app/week arguments on generic refresh.
- Separate-process provider/model file edits propagated into the running
  AiConfig without restarting the shell. The watcher starts after the initial
  configuration load creates the parent directory.
- All four affected top-level QML components compiled `Component.Ready` in a
  private Wayland compositor.

[Activity after correction, sample data](activity-intelligence-20261203/activity.png)

## Intelligence

Three backend test groups passed with fake upstream responses: protected local
HTTP routes/Origin checks, device-login progression, encrypted storage and
restart persistence, account-model discovery, streaming text, model rejection,
and voice session creation/deletion with an isolated account. No real login,
subscription or browser credentials were used.

The real native PySide/WebEngine window loaded against a local fixture inside
headless Sway, displayed its discovered model, submitted text and displayed the
streamed response. A fake microphone exercised failed-voice recovery; after
switching back to text every captured track reported `ended`. Chromium's sandbox
remained enabled. The test disables the browser GPU and supplies fake audio only
inside the private environment; these are not production flags.

[Text panel](activity-intelligence-20261203/assistant-text.png) ·
[Streamed response](activity-intelligence-20261203/assistant-response.png) ·
[Deliberately unavailable voice transport](activity-intelligence-20261203/voice-offline.png)

Screenshots use **sample activity, a fake account and fixture responses**.
They demonstrate the real UI, not a live paid-account conversation. No real
ChatGPT voice call was validated. The CLI bundled for voice is Codex 0.149.0;
its `realtime_conversation` feature exists and remains under development.

Reproducible captures live in `tools/reviews/intelligence/`. The Activity review
script is `tools/reviews/activity-page.py`, with the same private compositor and
built-source environment used by existing UI reviews. `tests/test_intelligence_service.mjs`
needs Node 24 and runs without external network access. The vendor pin/license
are committed; no runtime package download or compilation is required.

The production build is shell-only and verifies that the compositor derivation
has not changed. No Hyprland rebuild or user-desktop GUI test was performed.
