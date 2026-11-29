# Settings header and button material

Removed the visible back/forward pair from Settings; Alt+Left/Right navigation
remains. Page title now begins directly at the content inset.

The Settings button background uses the existing BoxGlass component, capsule
radius, subtle hover/press feedback, accent for selected/primary actions and a
focus ring. A Loader instantiates this material only for a window titled Settings;
other shell windows retain their existing button surface. No new per-button
capture source is introduced. Existing reduced-motion preference is honored.

Design basis: https://developer.apple.com/design/human-interface-guidelines/materials
and https://developer.apple.com/documentation/TechnologyOverviews/adopting-liquid-glass
The reference separates controls/navigation material from grouped content surfaces;
this change does not turn every settings card into refractive glass.

Validation: four Settings routes in English and Portuguese on a private headless
Sway compositor, before/after screenshots, all sixteen routes loaded. Inspected
header without history controls. Software captures establish layout/loading, not
GPU material parity with native Tahoe. No local compilation performed.
Artifacts: ~/.local/state/quickintosh/reviews/settings-controls-20261129/

Correction after user clarification: retain Back/Forward, remove Help (?). Glass
is opt-in only for the history buttons; regular buttons retain their prior surface.
History uses centered existing chevron image assets rather than text characters,
with foreground tint following theme. Private Appearance/Desktop routes loaded.

Final grouped-control correction: inspected Apple's current Settings history
illustration at https://support.apple.com/ja-jp/guide/mac-help/mchldfdf4f86/mac
(asset f603334cddc9a061881a324e0ad699f4.png) and the native Tahoe Network capture
https://512pixels.net/projects/aqua-screenshot-library/macos-26-tahoe/
Both show one horizontal capsule holding both chevrons, rather than two circles.
Changed to a 70×32 shared glass background with two 35×32 hit areas. The question
mark remains removed. Private QtTest clicks verified back then forward through
Appearance/Desktop; both routes loaded. Capture comparison is in
~/.local/state/quickintosh/reviews/settings-history-grouped-20261129/history-comparison.png
This correction was NOT applied to the user's Settings session.

Super+H runtime regression: repository already used `rice .. " browser"`, but
~/.config/hypr/hyprland.lua and the loaded binding still called `zen`. Patched only
that line and replaced only SUPER+H via hl.unbind/hl.bind. Verified one binding,
Default browser description, and xdg-settings reports ardia-browser.desktop.
Mocked launch verified desktop resolution without opening the browser; all 30
rice-shell unit tests passed. No unrelated host config or workspace reload.
