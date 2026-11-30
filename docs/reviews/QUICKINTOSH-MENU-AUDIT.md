# Quickintosh menu and identity review — 2026-11-29

Reference source revision a4144b3db29f9c075545524efc268e6f66e77ba5 (MIT, Rickky).
Product repository: https://github.com/Quickintosh/quickintosh.github.io

## Implemented

- Neutral backgrounds for Apple/application, tray, notification, shelf,
  desktop/widget and Downloads preference menus. Glass panels remain glass.
- Removed the obsolete desktop menu material picker and menu capture/frame
  callbacks where the new opaque surface makes them unnecessary.
- Settings navigation rows inset their content; selectors use 26 px menu rows,
  selected checkmarks, hover-only emphasis and reduced-motion-aware transitions.
- Control Center retains its edit content until exit completes; stale close
  callbacks do not dismiss a panel that has reopened. Existing add/remove/drag
  editor and backend actions remain the source of truth.
- About uses one standalone AboutCard, the supplied original Quickintosh PNG,
  theme-neutral background, real hardware information and local More Info action.
- Product-facing legacy names corrected in Settings, capture and Quick Look;
  own Quickshell windows identify as Quickintosh in the menubar. README and
  installation/example links point to the renamed repository.

Existing features, not missing implementations: Spotlight, clipboard, emoji,
screenshots/recording, desktop widgets, window previews, media controls and the
Control Center gallery/editor. No duplicate backend was added for these.

Intentionally excluded: replacing Notification Center with a calendar,
particle/dust dismissal, Quickintosh's explicitly ColorOS-inspired OutBack entrance,
replacement of lock/PAM security or installation scripts. Dependency names,
upstream source paths, protocol IDs, existing state paths and licence attribution
are technical compatibility/legal information, not product branding.

## Evidence and limits

Temporary assembled-source adapter regression, About integration/logo/navigation,
Settings text parser and startup router tests pass; Python and Nix parse pass.

Actual AboutCard, navigation row and selector components were rendered offscreen
with Qt 6.11.2 at scale 1, 1.25 and 1.5. About was rendered in both themes.
Selector comparisons render Quickintosh's actual SPopUp against TahoeCombo with the
same model/font/width. A test-only method opens the reference popup; visual code
is unchanged. Static services are supplied by fixtures for isolation. Unused
slider branches are stubs in the navigation-row harness, not slider validation.

Artifacts: ~/.local/state/quickintosh/reviews/quickintosh-final-20261129/
- about-dark-scale-{1,1.25,1.5}.png
- about-light-scale-{1,1.25,1.5}.png
- selectors-comparison-scale-{1,1.25,1.5}.png
- settings-row-scale-{1,1.25,1.5}.png
- selector-cycles.png: 20 interrupted cycles, 165 frames, 2667 ms, final popup closed.

Offscreen software rendering does not establish host GPU frame pacing or end-to-end
Control Center interaction. The private headless compositor failed to initialize;
no host compositor was restarted or modified for these tests. Full-panel visual
comparisons and host-GPU timing are therefore not validated by these artifacts.
The new identity changes have not been activated in the live session.

## Full-panel follow-up (headless)

The visible nested compositor was stopped when the user required no test windows.
Validation subsequently ran on a separate Sway headless output (`WLR_BACKENDS=headless`,
Pixman, a private /tmp runtime/home and no session D-Bus). No workspace or focus
operations were performed on the user's compositor during these tests.

Results:
- 48 Settings routes loaded; zero Loader errors. Eight selected routes were captured.
- Full Control Center: five baseline and five candidate captures; identical backend
  state and dimensions. Pixel equality passed before the intentional label/Focus
  design changes. After those changes, comparison checks dimensions/state rather
  than falsely requiring equal pictures.
- Four reopenings each: baseline animation completion 250/429/445/437 ms;
  candidate 248/447/444/430 ms. This software/headless sample is not evidence of a
  host GPU speed improvement. No timing regression is established by this noisy sample.
- Application menu: ten interrupted close/reopen cycles, final opened/animating/
  closing flags all false. Saved actual headless screenshot.
- Corrected an invalid Accessible.Group enum to Accessible.Grouping discovered in logs.
- Added the Display and Sound headings and aligned slider/icon rows below them.
- Fixed Focus white-on-white risk, using a white icon disc and contrasting moon.
- Made Downloads preference material application idempotent.

Reference: Apple's versioned macOS 26 Control Center guide:
https://support.apple.com/en-us/guide/mac-help/mchl50f94f8f/26/mac/26
Its S2200_ControlCenter illustration was downloaded for the comparison, not
recreated or described as a screenshot of Quickintosh.

Additional artifacts: ~/.local/state/quickintosh/reviews/tahoe-panels-20261129/
- control-center-comparison.png: Apple reference | previous | candidate
- application-menu.png; menu-cycles.json
- visual-result.json; baseline/candidate initial and reopen captures
- settings/pages.json: all 48 load results
- settings/{general,appearance,about,island,controlcenter,battery,desktop,menubar}.png

Limits: These do not establish pixel-identical macOS parity. Personal layout,
Linux-supported features, wallpaper/material context and hardware differ. The
Control Center's resize interaction and a complete end-to-end comparison of every
subpanel against Apple remain unvalidated; existing catalog layout is preserved.
This report intentionally separates implemented corrections from unverified scope.

Further corrections: menus now include an external RectangularShadow, which
renders the rounded shape without capturing the menu contents. Control Center
completion ownership follows NumberAnimation.running and progress, with a timer
fallback only when no animation is running. Its input region becomes empty as
soon as closing starts. The headless review exercises interruption with the
editor still open, immediate reopening and final cleanup. Enable this additional
regression with QI_CONTROL_LIFETIME_REVIEW=1 when comparing the new source.

## Exact pixel audit — selectors

`tools/visual/compare_pixels.py` compares same-size RGBA crops without implicit
rescaling, alignment or masking; reports exact percentage, within-2 percentage,
per-channel MAE/RMS, maximum difference and changed bounds, plus heatmap.
Explicit masks and crop coordinates are recorded; dimension mismatch is an error.

Reference is Quickintosh SPopUp, not native macOS. Equal model, font, width, renderer,
scale and state: the 250×90 popup crop improved from 25.9156% exact pixels to
99.8267% (22,461/22,500); all pixels are within 2 channel levels. Remaining 39
pixels are confined to the closed-button arrow beneath the translucent menu.
No exclusion mask was used. This does not establish macOS pixel parity.

Implemented measured changes: 26 px closed control and rows, right-aligned closed
value, 26 px text inset, independent checkmark slot, 6 px popup padding, 10 px
radius and reference border/fill values. Keyboard activation continues through
ComboBox's delegate; no separate application-selection backend was introduced.

`tests/check_selector_motion_ui.py` recorded 20 opening/closing traces in the
private headless compositor, with normal/reduced motion, monotonic opacity checks,
10 interrupted reversals and closed/hidden final state. Trace JSON is in
~/.local/state/quickintosh/reviews/pixel-audit-20261129/motion/selector-motion.json.
These timing samples measure this renderer, not native macOS animation curves.
Pixel artifacts are under pixel-audit-20261129/selector-{before,after}/.
