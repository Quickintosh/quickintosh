# Resource review: notification redesign through desktop placement

Scope: changes from `7146a57f` through `772a37c2`, including notification center,
banners, receipt/lifetime handling, Quick Look, Downloads stacking, native
composition, free desktop placement and full-screen grid bounds.

Constraints: preserve panel appearance, native Liquid Glass, preload behavior,
opening latency, responsiveness and native compositor animation. No frame-rate,
resolution or material-quality reduction; no unloading warmed panels.

## Findings and changes

| Area | Finding | Action |
| --- | --- | --- |
| Desktop labels | Native-rendered outlined text darkened every glyph edge | SF Pro Text Medium, same 12 logical-pixel size, Qt glyph rendering and a subtle single raised shadow; no texture blur or extra layer |
| Quick Look focus | Two 120 ms timers refreshed the same window list while acquiring focus | Consolidate focus request into the existing discovery timer; preserve immediate discovery and original retry interval |
| Quick Look drag metadata | Profiler flagged repeated MIME-data object conversion while the whole metadata object changed | Project stable URL/path/name/preview strings and share one MIME-data binding between title and image drags |
| Quick Look movement | A 260 ms QML progress animation remained after all visible motion moved to Hyprland | Remove the unused animations and their per-frame state writes; keep diagnostic progress at its two endpoints |
| Notification history | Each instantiated card could wake every 30 seconds while its window was hidden | Gate the timer on actual window visibility; refresh the timestamp immediately when resuming |
| Notification delegates | Large expanded groups require only viewport-adjacent card loaders | Preserve virtualization and reply draft keep-alive; do not unload warmed center |
| Banner lifecycle | Token-based removal is scheduled once at exit completion; expired regions have zero size | Preserve the crash/input fixes and compositor-owned surface lifetime |
| Downloads | Previous inverse GPU mask and second QML glass buffer were removed in native-composition fix | Confirm they remain absent; preserve normal native glass |
| Native stacking | Only title-matched previews defer to the Top-plane boundary; pending references are released at end of frame | Preserve ABI checks and hyprimate callback chaining; no new polling, subprocess or framebuffer |
| Desktop movement | Drag previews compute translated cells; positions persist on drop | Preserve group translation, edge checks and one commit per completed drop |
| Quick Look media | Viewport-sized decoded images are cached; original file is not decoded into a full-size GPU texture by default | Preserve cache/readiness gate; do not trade opening latency for reduced cache size |
| Backend lifetime | Helper stays ready and bounded caches retain metadata | Keep the worker; cold-starting it on every preview would violate the latency constraint |

The center's original source also contained two semicolons after grouped anchors;
the deployed build had normalized these already. Normalize the editable source as
well, so tests and packaged output use valid equivalent QML.

## Validation and limits

Private nested Hyprland tests use a disconnected session bus and isolated HOME.
Desktop placement and Quick Look tests passed; Quick Look covered images, large
JPEG, GIF, video, real pointer movement/resizing and close/reopen with native
glass plus hyprimate. Center tests passed with 103 notifications, 18 instantiated
cards in the stress viewport, draft retention, inline reply, hover controls,
reduced motion, repeated open/close and 480 create/dismiss operations.

Those are correctness/stress checks, not an FPS comparison on the physical GPU.
A live process snapshot is recorded privately for diagnosis; RSS includes Qt,
media and graphics caches accumulated before this change. It cannot attribute
memory to these commits or establish a before/after gain. No percentage RAM/CPU
saving is claimed from an uncontrolled desktop sample. The concrete savings are
one redundant focus timer, invisible per-card timer wakeups and unused per-frame
QML animation work. Native render passes and visual animation timing are unchanged.

Typography follows the installed SF Pro family and the requested desktop visual
convention. Qt/Linux rasterization is not Apple's CoreText, so pixel-identical
font rasterization is not claimed. Desktop text size is configurable on macOS:
https://support.apple.com/en-mt/guide/mac-help/mchld786f2cd/mac

## Profiler trace

Qt 6.11.2 qmlprofiler was attached only to the private Quick Look fixture, recording
JavaScript, bindings, signals, animations and memory. The private 7.2 MiB trace
was parsed with the installed Qt skill's trace parser. It identifies the drag
MIME-data binding/JavaScript conversion, geometry telemetry and IconResolver
startup among the hotspots. Stable primitive projections now prevent redundant
drag metadata reconstruction; startup icon resolution and geometry updates were
retained to preserve readiness and correct moving-window input geometry.

The instrumented run terminated at a preview-state assertion after partial
interaction; it is diagnostic evidence, not a passing correctness or frame-rate
benchmark. The non-instrumented fixture is used for functional acceptance.
No speedup percentage is inferred from nested software rendering or inclusive
profiler timings. The trace and process sample remain private, outside Git.
