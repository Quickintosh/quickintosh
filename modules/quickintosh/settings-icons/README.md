# macOS-inspired settings icon family

Original AI-generated PNG artwork, authored as a consistent family using the Apple HIG and generate-icons design guidance. Sidebar: colored continuous-corner tiles with simple white pictograms; Control Center: white template-style symbols. No mixed Linux theme artwork or font glyph replacements. Original sheets are retained locally or identified by digest. Each shipping PNG is extracted from generated artwork, never drawn by application code.

Sidebar assets: 256 px with a nominal 240px tile and transparent filtering margin, rendered at the configured 19/23/27 px. Control symbols: 128 px, rendered at 24 px. Preserve transparent padding, use smooth sampling and mipmaps. Inspect at the actual display sizes before accepting changes.

## Tahoe artwork

The seven generated source sheets and standalone sound artwork (a6e5.png) are in `tahoe/`. The manifest `sidebar-alpha-provenance.json` records each output hash.
For sheets stored here, `atlas` names the file. For later selections,
`atlasSha256` identifies the original generated sheet without bundling rejected
variants. Cells are zero-based in row order. The later sheets use `columns`
to record their grid width. The 0ee4, 30d5, 7f67 and c94f sheets use two columns, the others use four.
Energy replaces Battery on desktops. The original macos-sidebar atlas is
retained for legacy assets. The chevron is extracted from the supplied light
toolbar screenshot and mirrored for Forward.

The exported tiles have their exterior background removed, with a soft alpha
edge and an 8 px transparent inset. SettingsSidebarIcon compensates for that
margin and decodes at the current screen density. Sidebar colors are baked
into the artwork. Keep these files out of legacy normalization passes.

## Validation

Run `tests/test_settings_icon_alpha.py` to check dimensions, alpha and hashes.
The private compositor test in `tests/test_settings_sidebar_icons_ui.py`
checks 48 catalog tiles at three sizes and four scales. It captures both
toolbar themes at rest, hover, press and release, and exercises both directions.
