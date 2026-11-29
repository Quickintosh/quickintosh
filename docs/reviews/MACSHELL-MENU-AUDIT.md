# Quickintosh menu and identity review — 2026-11-29

Reference checkout: 0-ss/MacShell a4144b3db29f9c075545524efc268e6f66e77ba5.
Product repository: https://github.com/anglesofsin/quickintosh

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
particle/dust dismissal, MacShell's explicitly ColorOS-inspired OutBack entrance,
replacement of lock/PAM security or installation scripts. Dependency names,
upstream source paths, protocol IDs, existing state paths and licence attribution
are technical compatibility/legal information, not product branding.

## Evidence and limits

Temporary assembled-source adapter regression, About integration/logo/navigation,
Settings text parser and startup router tests pass; Python and Nix parse pass.

Actual AboutCard, navigation row and selector components were rendered offscreen
with Qt 6.11.2 at scale 1, 1.25 and 1.5. About was rendered in both themes.
Selector comparisons render MacShell's actual SPopUp against TahoeCombo with the
same model/font/width. A test-only method opens the reference popup; visual code
is unchanged. Static services are supplied by fixtures for isolation. Unused
slider branches are stubs in the navigation-row harness, not slider validation.

Artifacts: ~/.local/state/quickintosh/reviews/macshell-final-20261129/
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
