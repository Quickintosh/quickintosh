# Inteligence popup and account recovery — 4 December 2026

The previous screenshot exposed two independent defects: an ordinary movable
application surface instead of a fixed popup, and an unusable model/authentication
state. This revision replaces QWidget/WebEngine with Qt Quick WebEngine and a
small LayerShellQt bridge. The popup is anchored 14 px from the right and 43 px
from the top (visible pill inset adds 3 px), is absent from application windows,
and closes when focus moves elsewhere. No window move handler remains.

HyprGlass renders behind the two translucent contours. The former pale fill and
application-window frame are gone. The native compositor capture is used in the
comparison, not a CSS glass simulation.

![Before and actual isolated compositor capture](media/inteligence-popup-20261204/comparison.png)

## Authentication and models

A real request using the account connected to this assistant returned 401
`token_revoked`. Its refresh endpoint also returned 401. A new login is required;
this cannot be fixed by inventing a model or retrying continuously. Recovery now
performs one shared refresh attempt for concurrent requests, persists a rejected
login as expired, and offers Sign In. Transient network errors do not erase it.

`supported_in_api=false` must not exclude a subscription model. The corrected
filter retains conversation models exposed by the account while excluding hidden
internal review/reserve entries. Tests include this distinction. Retry refreshes
the model list instead of submitting forever with an empty model selection.

## Validation

- Eight Node test groups pass: local authorization, persistence, streaming,
  signaling, model filtering, concurrent token recovery and revoked-login state.
- Four existing glass migration tests pass.
- A private hardware-rendered headless Sway hosts the exact installed Hyprland
  and matching HyprGlass plugin. HOME, runtime and D-Bus are separate. Its real
  layer reports `quickintosh-inteligence`, x1556/y43 and width350 on 1920×1080.
  Heights follow content: 46 px idle/voice, 127 px answer, 162 px quota.
- The assistant is absent from `hyprctl clients`. An unrelated private window
  receives focus and the popup dismisses. Actual compositor pixels were captured
  for typing, response, voice and quota states.
- The real browser SDK connects to a local WebRTC peer with synthetic audio;
  all microphone tracks end when switching to text. This does not prove a live
  ChatGPT voice session or entitlement. The account owner agreed to sign in again
  after correction for the final live check.
- The revoked-token fixture displays the sign-in card, not a generic model error.

Reproduction: `tools/reviews/intelligence/capture-native.py` and
`tools/reviews/intelligence/compare-popup.py`; setup is documented in their README.

## Floating window memory

Hyprland 0.57 exposes explicit floating toggles through `window.update_state`.
The memory module listened only to `window.update_rules`, so a toggle could be
missed until an unrelated rule refresh. It now listens to the floating state
change while retaining existing profile, canvas, special-workspace and dialog
exclusions. The regression exercises the actual state-change event; default
floating windows are still not learned as an explicit preference.

The final native test imported the shipped assistant from
`/nix/store/h517n12wdzxlk7vhlf2cq7vasd8lqf0l-quickintosh-source-unstable-6e8f51b8`.
The floating regression additionally opened a real Qt Quick window in that same
private compositor, toggled floating, resized it to 800×560, closed and reopened
it. Result: `floating=true`, `size=[800,560]`, with those dimensions persisted.
The shell-only package built successfully at
`/nix/store/yss08clid3gwvvc8v1z9cp7qmdm5hffh-quickintosh`; Hyprland was not rebuilt.
