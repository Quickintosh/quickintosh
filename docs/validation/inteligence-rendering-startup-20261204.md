# Inteligence rendering, persistence and startup

Changes requested after the ChatGPT web connection was validated by the owner:
internal citation/link glyphs were visible, Markdown appeared literally, other
panels dismissed the assistant, and the voice connection took time to start.

- Added a bounded, DOM-only renderer: removes website citation/reference controls,
  displays bold/inline code/HTTP(S) links, leaves arbitrary HTML as literal text.
  Response updates batch into animation frames; no added renderer dependency.
- The assistant no longer owns StatusMenuState or listens to MenuCoordinator,
  screenshot or Settings-open dismissal signals. Escape and normal window close
  requests do not hide it. Either Intelligence toggle hides it regardless of mode.
- Account/prefs read in parallel. WebRTC SDP starts at the first usable local
  candidate; absent-candidate timeout/cancellation are preserved. No voice socket
  is preconnected, no microphone runs hidden, and engine retention stays 20 s.

## Evidence and limits

21 Node cases passed, including safe HTML/link rendering, partial citation chunks,
first-candidate negotiation, no-candidate timeout and cancellation, account and
transport regressions. A controlled peer exposed a candidate after 30 ms and
finished gathering after 500 ms: signaling began at ~51 ms. This is a controlled
negotiation test, **not** a measurement of ChatGPT server response time.

The real native popup under private headless Hyprland/HyprGlass displayed a
fixture reply with bold, a usable link and no private markers. Text used zero
microphone tracks; the synthetic voice connection worked, and tracks ended on
mode change. Escape and window-close requests kept the popup visible. Tests used
separate HOME/runtime/D-Bus; no user desktop focus or microphone was used.

The production coordinator + actual native process test exercises Control Center,
notifications, Apple menu, Spotlight, legacy AI panel, tray/context menus and a
panel opening during cold startup. They must preserve the popup, and either
explicit toggle must hide it. The existing test flag retains its historical name
`QUICKINTOSH_REVIEW_EXCLUSIVITY` but now tests this coexistence policy.

A separate isolated hardware-rendered sample measured cold content ready at
1240.90 ms, retained-engine reopen at 45.85 ms, visible close at 2.63 ms. Open PSS
was 282.69 MiB; the hidden retained engine was ~334.6 MiB, frozen with no additional
frames or GPU-engine time during the one-second observation. CPU accumulated
0.03 s excluding profiling in that sample. The private test shortens retention
to four seconds and verifies retirement. These are local sample measurements,
not guaranteed timings or broad performance gains. An attempted paired benchmark
had a compositor startup failure, so its before/after timing delta is not used.

A completely cold launch cannot be promised instantaneous without preloading;
WebRTC/server latency also remains. No extra always-running call was introduced.

![Actual private Qt capture with fixture text](media/inteligence-rendering-20261204/response.png)
