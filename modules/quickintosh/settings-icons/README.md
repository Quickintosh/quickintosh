# macOS-inspired settings icon family

Original AI-generated PNG artwork, authored as a consistent family using the Apple HIG and generate-icons design guidance. The sidebar uses full-color tiles in Standard and graphite tiles with bright colored symbols in Dark. Control Center uses white template-style symbols. No mixed Linux theme artwork or font glyph replacements. Original sheets are retained locally or identified by digest. Each shipping PNG is extracted from generated artwork, never drawn by application code.

Sidebar assets are 256 px with a nominal 240 px tile and transparent filtering margin. The sidebar renders them at 17, 20 or 23 logical pixels and settings rows at 22 px. Control symbols are 128 px, rendered at 24 px. Preserve transparent padding and smooth sampling. Inspect at the actual display sizes before accepting changes.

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

## Dark appearance and Menu Bar

The catalog and the Menu Bar page share artwork for the same setting. Each
catalog ID has its own standard PNG. The dark variant uses the same filename
in `assets/dark/`. Energy covers desktops without a battery. Desktop & Dock
keeps the previously approved dark PNG. The other new images were extracted
from original generated atlases, using the approved Desktop & Dock alpha as
a common sampling margin. `settings-artwork.json` records source digests and
zero-based cells in reading order. Atlases 5 and 7 have two rows of four,
atlas 8 is two by two, and the rest are four by four.

Menu Bar bindings live in `../tahoe-ui/menu_icons.py`. Add a mapping and both PNGs
for each new setting. The build rejects gaps and duplicate assignments. Dark
uses the authored PNG without a brightness filter. Clear and Tinted use the
same dark source for their monochrome treatments.

## Validation

Run `tests/test_settings_icon_alpha.py` and `tests/test_settings_menu_icons.py` to check dimensions, alpha, hashes, contrast and mapping.
The private compositor test in `tests/test_settings_sidebar_icons_ui.py`
checks the catalog and all 29 Menu Bar options at six sizes and four scales. It exercises conditional rows and disabled controls. It captures both
toolbar themes at rest, hover, press and release, and exercises both directions.
