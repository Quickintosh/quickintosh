# Inteligence: local harness, approvals, models and media

This review uses separate HOME/XDG directories and a private headless compositor.
No GUI tests interact with the owner's desktop, input devices, microphone or
system audio. The approval screenshot shows **synthetic task data in the real
production popup**, rather than a mockup drawn as an image.

![Native approval popup](inteligence-20261204/approval.png)

## Implementation checked

- Single ChatGPT Web account for voice and the isolated web-backed project harness.
- Manual / automatic project sandbox / full-control execution modes. Direct user
  speech and typing use the same explicit local command parser. Ordinary messages
  steer the active task instead of starting duplicate executors.
- Queued command/file/permission approvals, bounded MCP forms and HTTPS connection
  links; scoped accept/decline results. Leaving an unrestricted running turn stops
  and resumes it with the newly restricted policy.
- Spoken approval requests, voice accept/decline and the microphone-to-Stop button.
  Hiding the panel does not cancel the task. Background desktop access is separately
  controlled and requires a live task owner/capability.
- Captured screen metadata includes the thumbnail scale and global logical origin
  for coordinate conversion. Capture is on demand and frame-rate bounded.
- Optional microphone/system-output mixing; tracks, graph and stream close with
  the voice surface. System audio is suppressed during assistant speech. Audio
  capture requests 50 ms latency / 25 ms processing blocks.
- Per-account model discovery imports the exact pinned upstream detector and
  routing functions; no static UI catalog. Available efforts/context limits are
  used by the selected project model. Discovery is cached, single-flight, bounded
  and not repeatedly retried after failure.
- Private SQLite history, streamed-turn upserts, search/archive/rename/export/delete,
  paged UI, automatic active-task resume and project-folder conversation selection.
- Four noninteractive edge shader strips unload when the brief animation completes.

## Evidence

`node --test tests/test_inteligence_*.mjs tests/test_intelligence_service.mjs`
passes 40 tests. Python discovery for `test_inteligence_*.py` passes 8 tests.

`tools/reviews/intelligence/native-harness.mjs` runs the **actual installed Codex
app-server** with a loopback synthetic Responses model. It executes a real command
in a temporary project, checks the generated file, and makes two local model
requests. It uses neither an OpenAI account nor an external model endpoint. The
regular tool surface, with code mode disabled as expected by the web adapter, is
used for this check.

The private native approval fixture exercises Allow once, Decline, Stop, the spoken
question's outgoing voice-protocol message, an injected user voice transcript,
voice acceptance, typed full-control selection, voice manual-mode selection and
the square Stop control. This verifies the integration/protocol flow; it does not
establish live speech-recognition quality or upstream network latency.

The actual native Settings page was exercised for voice/model preference writes,
dynamic model/effort data, empty connector/MCP form validation, cancellation,
centered deletion confirmation, access modes and option persistence. The native
popup was checked for its layer role, position, geometry, explicit dismissal and
media cleanup. The glow fixture observed four layers during the effect and zero
afterward. Source imports for the packaged upstream detector were verified; a
synthetic Plus capability profile yields six upstream routes.

An isolated idle backend sample over 1.5 seconds used 0.438 ms CPU, 101 MiB RSS,
with no child process and no active harness/browser. This is one local sample,
not a comparative performance claim or a guarantee of network connection time.

## Reproduction

The capture entry point is `tools/reviews/intelligence/capture-native.py`. Supply
its `QUICKINTOSH_TEST_*` paths from the matching built Qt/Quickshell/Hyprland/glass
closure; it always creates its own compositor, HOME and runtime. Select:

- `QUICKINTOSH_REVIEW_APPROVAL=1`: approval capture and voice/text/button flows.
- `QUICKINTOSH_REVIEW_SETTINGS_ONLY=1`: native Settings flow.
- `QUICKINTOSH_REVIEW_GLOW=1`: actual shader/layer lifecycle.
- `QUICKINTOSH_REVIEW_EXCLUSIVITY=1`: popup/coordinator coexistence.

`QUICKINTOSH_REVIEW_SOURCE` points to the built `intelligence` directory.
`QUICKINTOSH_REVIEW_PACKAGE` supplies its wrapper/import paths. Test-only peers,
account data and catalog probes are confined to `tools/reviews/intelligence`;
production entry points never activate them through a setting or environment flag.

## Limits that require the owner

The actual ChatGPT browser session must be reconnected once to populate this
integration's own cookies. Full project execution requires the owner's developer
connector and tunnel runtime key. A live cloud turn, real STT/TTS and account-specific
model discovery cannot be claimed as verified until those are configured. Offline
fixtures are explicitly identified and do not claim cloud success.

The custom project approval card follows the existing native glass popup style.
There is no claim of pixel-identical macOS command approvals: this is Quickintosh's
local harness UI. Apple's documented Siri/ChatGPT confirmation flow is referenced
in [Apple's guide](https://support.apple.com/en-gb/guide/mac-help/mchlfc5cf131/mac).

## Final packaged review

The final Nix package is
`/nix/store/ckb9cpc1sv2bf89g36pcdfg7xh6nibff-quickintosh`, with source
`/nix/store/xcy355x2kzsin0j7ycv7l35n8g4pvdj2-quickintosh-source-unstable-6e8f51b8`.
Every non-vendored Intelligence source file was compared byte for byte with the
reviewed worktree. The build guard confirmed the unchanged compositor derivation;
no Hyprland rebuild was allowed.

Packaged native-popup/media, approval voice/text/button, coordinator, Settings
and glow checks passed. Settings were also run in Portuguese and Spanish using
their actual catalogs. Earlier fixture timing races were corrected by waiting for
completed preference writes, rather than advancing while the queue was busy.
There were no production changes needed for those fixture races.

The cloud-account limitations above still apply; these packaged checks do not
substitute for configuring and exercising the owner's actual connector.

### Full-shell registration regression

The first session activation exposed a missing entry in `components/qmldir` for
`IntelligenceEdgeGlow`. Separate component fixtures had registered their local
copy, so those checks did not cover production module resolution. The previous
working package was restored immediately. The integration now registers the type
in the real module, and `full-shell-fixture.py` loads the entire production shell
without removing any panels; its initial private check loaded six layers.

Use `QUICKINTOSH_REVIEW_FULL_SHELL=1` for this additional regression gate. The
fixture uses a child subreaper to clean up only its own descendants. The glow
fixture also asserts that the type exists in the packaged component registry.
The first activation is not counted as successful; the corrected package must
pass this gate before reactivation.

The final control review also covers a signed-out/expired-login popup: Stop stays
available, and no microphone track opens without an authenticated voice session.
A hidden task's completed result is restored on reopening, its square Stop button
returns to microphone mode, and completion speech is not replayed unnecessarily.

A separate regression check prevents a newly selected conversation from displaying
the completed result belonging to another chat.
