# Inteligence popup responsiveness and exclusive ownership

## Changes

Opening/closing no longer starts a new Qt/WebEngine process for every shortcut.
The shell sends warm commands directly over a private Unix socket; a lightweight
Python controller handles cold startup only. A startup lock and a process marker
prevent duplicate engines. Pending cold opens can be cancelled before mapping.
The native socket reads commands asynchronously without blocking the GUI thread.

Visual dismissal now unmaps the layer immediately. Microphone tracks, the text
request and the voice backend are cancelled/cleaned up separately. The hidden
WebEngine page is frozen, stops rendering and is retained for **at most 20 seconds**
for fast reopens; it then exits to release memory. A short-lived cache is a tradeoff:
hidden engine memory is temporarily retained, rather than claiming zero RAM while
still offering warm reopen. It is not started eagerly at login.

Model discovery is cached for 60 seconds, concurrent reads share one request, and
login/logout invalidates the cache. Reopening refreshes local preferences without
rediscovering remote models each time. No periodic model polling was added.

The native popup registers an owner with the same StatusMenuState coordinator
used by Control Center, notifications, Apple, Spotlight, volume and tray menus.
Opening either side closes the previous owner. MenuCoordinator also links desktop
and other context menus. Settings and capture actions dismiss the popup. Repeating
the assistant shortcut toggles it without a close-and-reopen race.

## Isolated measurements

Same real Qt/WebEngine view and synthetic local WebRTC peer, in a private headless
compositor, with GPU rendering enabled. The close test injects **1,000 ms of voice
server-cleanup latency** to reproduce a slow cleanup; this is a controlled test,
not a claim every real connection has exactly that latency.

| Measurement | Previous package | Updated |
|---|---:|---:|
| Visual close, delayed cleanup | 1,015.51 ms | 4.14 ms |
| Reopen first frame, retained process | process restarted | 3.07 ms |
| Reopen ready for text | process restarted | 47.52 ms |
| Cold UI ready, this paired run | 1,425.91 ms | 1,270.97 ms |
| Open process-tree PSS | 285.01 MiB | 283.95 MiB |
| New frames while hidden, 1 s | — | 0 |

A separate warm run measured 46.98 ms ready, 1.96 ms visual close, no hidden frames,
0.02 CPU-seconds over the hidden sample excluding profiler work, and approximately
0.22 ms of accumulated GPU-engine time during that second. `/proc` DRM-engine
counters include available engines across the popup process tree; they are not
whole-system GPU utilization. PSS includes renderer/GPU helpers and varies with
shared-library accounting and system load. No meaningful reduction in **open** RAM
is claimed. The hidden retained voice-engine sample was approximately 338 MiB;
that memory is released when the bounded retention period expires.

Cold startup varied from roughly 1–2 seconds across runs. Warm latency does not
mean the first WebEngine startup is instant, and remote voice establishment still
depends on network/account availability. The CSS/material and compositor glass
preset were not changed by this optimization.

Raw reports: [before](media/inteligence-efficiency-20261204/before.json),
[after](media/inteligence-efficiency-20261204/after.json),
[steady-state sample](media/inteligence-efficiency-20261204/after-steady.json).

## Functional checks

- Real SDK/local peer connects; microphone tracks are ended on mode switch.
- QML coordinator and actual native process tested both directions for CC,
  notifications, Apple, Spotlight, AI and tray, with native PID reuse.
- Repeated shortcut toggles, context menu ownership and cancellation during cold
  startup are exercised by `exclusivity.py`. Panel contents are omitted from this
  flow test; their actual production coordinator is used verbatim.
- A retired process exits, rather than ignoring its own quit request through its
  popup close handler. No permanently hidden renderer is kept alive.
- Controller tests verify close never starts the backend/Qt, pending startup has
  only one engine, and a resident receives the command without another process.
- Existing authentication, model, streaming, voice-error and migration tests remain.

Reproduce with `tools/reviews/intelligence/benchmark.py` and
`tools/reviews/intelligence/capture-native.py`; environment details are documented
in the [review README](../../tools/reviews/intelligence/README.md).

## Packaged validation

Final shell-only package:
`/nix/store/46dsar829agknrb7r6kq7482q2lgh13q-quickintosh`.
Seven production popup/controller/source files match the checkout byte for byte;
the generated singleton has its interpreter template replaced. The packaged
production helper and coordinator passed both directions for all five root panel
flags, tray/context menus, repeated same-mode toggles, PID reuse, and cancellation
before a cold popup maps. Twelve backend test groups, three controller tests and
four glass migration tests passed. The Hyprland binary was not rebuilt.
