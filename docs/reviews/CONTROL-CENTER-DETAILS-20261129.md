# Compact Control Center corrections

Reference: user-provided Tahoe Focus and empty Now Playing images, plus the
reported current Quickintosh screenshots. These changes preserve the existing
panel glass renderer and user control arrangement.

- Focus: wrapping two-line name with separate On status; no single-line ellipsis.
- Empty player: translucent 42 px rounded artwork placeholder instead of the
  music-app fallback, with title below and playback controls retained.
- Bluetooth: remove the extra inner disc; retain the outer control and hit area.
- Edit Controls: remove the additional black tint in favor of a light translucent
  surface, retaining its dimensions and action.

Validation: private Sway headless compositor with independent HOME/runtime and
no session D-Bus. Captured before/after under identical empty-player and enabled
Focus state. Four reopen cycles per version plus interrupted editor close/reopen
passed. Adapter repeat application preserves identical bytes. Python syntax passed.
No session activation, compositor rebuild or local compilation performed.

Artifacts: ~/.local/state/quickintosh/reviews/cc-details-20261129/
The software captures verify layout and nested shapes, not the live compositor's
Liquid Glass material. A black/transparent capture is not a replacement material.
Screenshots do not establish complete macOS pixel parity or GPU frame pacing.
