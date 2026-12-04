# Intelligence private UI review

`capture.py` starts headless Sway and the real native assistant against a local
fixture. It never contacts OpenAI or opens a user profile. Images and logs are
written under the printed temporary directory, with a separate HOME and runtime.
Production code is imported directly; only the account/remote transport is fake.

Set `QUICKINTOSH_TEST_SWAY`, `QUICKINTOSH_TEST_PYSIDE` and
`QUICKINTOSH_TEST_WEBENGINE_PROCESS` to installed matching binaries, then run
`python3 tools/reviews/intelligence/capture.py`.

The fixture sends text, captures the result, establishes a real local WebRTC peer
connection with a fake microphone, returns to text and logs that every
microphone track is ended. It also verifies a usage-limit response and that
no model select exists in the compact surface. Browser GPU disabling and fake audio flags are for
this isolated review only. Chromium's sandbox stays enabled. Set
`QUICKINTOSH_REVIEW_SIGNED_OUT=1` to capture the sign-in state instead.

`compare.py CAPTURE_DIRECTORY OUTPUT.png` fetches the three cited actual Tahoe
reference screenshots and composes them beside the unchanged isolated captures.
Only the comparison layout is composed; the UI itself is captured from Qt.

## Native popup and glass review

`capture-native.py` runs hardware-rendered headless Sway and a nested Hyprland
with a private HOME/runtime and no user D-Bus. It needs an accessible render
node, matching `QUICKINTOSH_TEST_HYPRLAND`/`QUICKINTOSH_TEST_GLASS`, plus
`QUICKINTOSH_TEST_SWAYBG` and `QUICKINTOSH_TEST_WALLPAPER`. The existing Sway,
PySide and WebEngine process variables are also required. Supply the built
`QUICKINTOSH_INTELIGENCE_POPUP` library and
`QUICKINTOSH_INTELIGENCE_QML_IMPORTS` exactly as in the packaged launcher.

The test asserts that the assistant is absent from native application windows,
checks its layer namespace, top/right offsets and dimensions, captures real
compositor pixels with HyprGlass loaded, and focuses another private client to
verify dismissal. Set `QUICKINTOSH_REVIEW_AUTH_REVOKED=1` for the expired-token
login case. Set `QUICKINTOSH_REVIEW_SOURCE` to the packaged intelligence
directory to test shipped sources rather than the checkout. Voice uses a real
local WebRTC peer and synthetic audio, never a real user microphone or account.

## Timing, resources and exclusive panels

`benchmark.py OLD_INTELLIGENCE_DIRECTORY` compares the real shipped view with
the checkout under private headless Sway. It uses GPU rendering, a local WebRTC
peer with synthetic audio, and an explicit one-second delayed voice cleanup.
Reports include cold/content-ready times, visual-close time, retained-process
reopen times, process-tree PSS, CPU and available DRM-engine counters. The private
idle timeout is shortened to four seconds to verify process retirement.

Set `QUICKINTOSH_REVIEW_EXCLUSIVITY=1` and `QUICKINTOSH_TEST_QS` when running
`capture-native.py` to exercise the production shell coordinator and real native
popup. It tests both directions of panel/menu ownership, direct socket reuse,
repeated toggles and cancellation while cold startup is pending. Panel contents
are omitted; the coordinator/helper come from the selected production source.
