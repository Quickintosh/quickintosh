# Settings language and inset corrections

Late page generation happened after the original localization pass. Presentation
properties in those pages, and custom rows, therefore missed I18n bindings.
The final adapter now runs after every page generator, merges catalogs without
removing additions, and supplies unambiguous aliases for earlier localized values.
IDs, choice models, configuration values, actions and commands remain unchanged.

SettingsRow no longer adds ten pixels inside the grouped card's own inset.
Appearance custom cards use the same sixteen-pixel inner margin. This aligns
ordinary labels, sliders, switches and custom descriptive lines.

Hot Corners now uses an action footer button with no decorative icon or duplicate
section heading. Its modal editor is centered on the window overlay, bounded by
the window and scrollable. Restore Defaults is a single enabled/disabled action
footer, retaining the original reset handler and availability rule. It no longer
contains a duplicate label or low-resolution reset icon. Selection menus retain
selected-item anchoring; this is distinct from modal editor placement.

References:
https://support.apple.com/en-gb/guide/mac-help/mchlp1119/mac
https://developer.apple.com/design/human-interface-guidelines/pop-up-buttons

Validation: private headless Sway and temporary HOME/runtime/D-Bus. Before/after
captures for Appearance, Desktop & Dock, Displays, Windows & Effects, each in
English and Portuguese. All sixteen routes loaded. Hot Corners editor bounds and
open/close checked in both locales. Catalog checks cover en, pt_BR, fr and es;
new extended Portuguese entries do not imply every French/Spanish label is newly
translated. Adapter repeated application preserves identical source/catalog bytes.
No production session change, heavy build or host focus manipulation.

Artifacts: ~/.local/state/quickintosh/reviews/settings-refinement-20261129/
Software captures validate layout/loading, not production GPU effects or pixel
identity to a controlled Tahoe installation. Native hardware monitor state is not
available in the isolated compositor; live display configuration is not applied.
