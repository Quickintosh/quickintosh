# Memory efficiency — 2026-11-28

## Change shipped

`modules/quickintosh/memory-efficiency/integrate.py` is the final QML assembly pass.
It bounds the desktop replicas used inside glass backdrops to file cells that
can intersect the framebuffer (with padding), and avoids building a replica
before its backdrop first requires it. Once prepared, replicas remain prepared.
The interactive desktop model is unchanged.

No preferences, quality settings, effects, animation timings, icons, video
resolution or frame-rate settings were changed. In particular, this does not
cache/freeze live glass, change the native Hyprglass plugin, unload prepared
ScreencopyView objects, or share textures between different QQuickWindows.

## Evidence

- Real process inspection confirmed high private memory, not merely shared
  library RSS. The initial main-shell measurement was 2.31 GiB RSS, 2.16 GiB PSS,
  with about 290 MiB proportional swap. Settings was a separate process.
- A private QML creation trace showed 13,770 desktop Image and 13,770 Text
  creations across backdrop replicas. The recorded decoded-image dimensions
  totalled only about 7.2 MiB as a simple RGBA estimate; image compression alone
  would not explain the gigabytes.
- The synthetic desktop test reduced each replica from 153 to 40 Image
  delegates. Eight captures, including immediate captures on six reopenings,
  were identical in RGB and alpha. Prepared delegates stayed resident while
  hidden. Files outside the framebuffer were the delegates removed.
- The real panel/Island test completed 32 open/close pairs with the same
  capture-guard plugin used in production, private HOME/config/state, no user
  bus, and a private compositor. Its two post-cycle samples were 902,852 and
  904,192 KiB RSS; 704,150 and 709,968 KiB PSS; 594,304 and 601,328 KiB private
  dirty memory; no proportional swap. This is a software-rendered test, not a
  prediction for another GPU or the user's full desktop workload.
- `nix build .#shell-source --no-link --print-out-paths` passed with the final
  production integrator ordering.
- The relative-input inventory passed: 139 Nix path references, 19 shortcut
  helpers and 14 transitive helper dependencies.
- The banner assembly regression tests passed (2). Existing Dock/workspace/
  wallpaper UI test modules were skipped because their dedicated fixtures were
  not configured for this run; they are not counted as successful UI tests.

Frame statistics from the panel test include stationary panels and are not
animation p95 measurements. IPC roundtrip includes CLI startup and is not
click-to-first-paint latency. Visual first-frame evidence comes from the
separate deterministic replica test. No full-system performance guarantee is
inferred from either.

## Rejected experiments

The first prototype destroyed desktop and window-capture replicas after 2.5
seconds. It passed the pixel fixture but a real-panel run had a multi-second
operation, so the release policy was removed. It is not installed.

Limiting malloc arenas to four did not show a consistent memory gain and was
not installed. An artwork-Canvas lifecycle experiment also failed to establish
a gain and was removed; artwork sampling remains unchanged.

One prolonged private-compositor run without capture guard failed with an
invalid Wayland object. The guarded rerun completed. That failure is not
presented as a fixed shell bug or a passed run.

## Current-session activation and remaining scope

The current session was activated using a source overlay that changes only
`components/glass/DesktopSnapshot.qml`, preserving the exact other active
sources, including the Ardia menu integration. The canonical production build
includes the same transformation. The prior source was retained locally for
rollback. Settings and application processes were not restarted.

A restart independently releases accumulated allocations. Live figures after
activation therefore establish the current footprint, not a percentage gain
attributable solely to this patch. Repeat an equivalent long workload before
claiming a long-term reduction or absence of leaks. Native allocations, driver
retention and cross-window scene ownership remain possible further work; no
aggressive reclamation is enabled without evidence that reopening and live
backgrounds remain correct.

Private raw traces, process environments and personal screenshots are not
included in Git. Local evidence is under
`~/.local/state/quickintosh/reviews/memory-*-20261128/` and the detailed initial
diagnosis is in `~/.local/state/quickintosh/reports/quickintosh-memory-2026-11-28.md`.
