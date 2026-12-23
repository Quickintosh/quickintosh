# macOS-inspired settings icon family

The Settings PNGs combine macOS screen captures and generated artwork. The sidebar uses full-color tiles in Standard and graphite tiles with bright colored symbols in Dark. Control Center uses white template-style symbols. No mixed Linux theme artwork or font glyph replacements. Original sheets are retained locally or identified by digest. The application loads PNGs directly.

The light Tahoe-Icones-v2 sidebar PNGs are 128 px with a shared rounded alpha mask. Other sidebar assets are 256 px with a nominal 240 px tile and a transparent filtering margin. The sidebar renders them at 17, 20 or 23 logical pixels and settings rows at 22 px. Control symbols are 128 px, rendered at 24 px. Preserve transparent padding and smooth sampling. Inspect at the actual display sizes before accepting changes.

## Tahoe artwork

The seven generated source sheets and standalone sound artwork (a6e5.png) are in `tahoe/`. The manifest `sidebar-alpha-provenance.json` records each output hash.
For sheets stored here, `atlas` names the file. For later selections,
`atlasSha256` identifies the original generated sheet without bundling rejected
variants. Cells are zero-based in row order. The later sheets use `columns`
to record their grid width. The 0ee4, 30d5, 7f67 and c94f sheets use two columns, the others use four.
Energy replaces Battery on desktops. The PNGs are in `shell/src/assets/icons/settings-png/`. The original macos-sidebar atlas is
retained for legacy assets. The chevron is extracted from the supplied light
toolbar screenshot and mirrored for Forward.

The 256 px tiles have their exterior background removed, with a soft alpha
edge and an 8 px transparent inset. SettingsSidebarIcon compensates for that
margin and decodes at the current screen density. Sidebar colors are baked
into the artwork. Keep these files out of legacy normalization passes.

The light Island, Mobile Hotspot and File Servers tiles use standalone generated
masters based on the Focus, Wi-Fi and Users gradients. The alpha manifest
records each master digest and crop (left, top, width, height) before fitting
the 240 px artwork inside the existing Energy mask. Mobile Hotspot keeps
the original Sharing tile in Dark, Clear and Tinted styles. The dark hotspot PNG
is the same image as sharing.png.

## Dark appearance and Menu Bar

The catalog and the Menu Bar page share artwork for the same setting. Each
catalog ID has its own standard PNG. The dark variant uses the same filename
in `shell/src/assets/icons/settings-png/dark/`. Energy covers desktops without a battery. Brightness shares the Displays
sun. The Menu Bar Siri control has its own orb, separate from Intelligence
& Assistant in the sidebar.

### Sources and scope

The light sidebar crops and the Appearance previews use the Tahoe capture collection credited below. The previews load only the three appearance swatches and the multicolor button from `tahoe-appearance.png`.

The `sources` and `dark` sections in `settings-artwork.json` record source
digests, pixel crops and final PNG hashes. Coordinates refer to the original
screenshots before scaling, cropping past the matte and applying the common
transparent margin. The 256 px exports retain the detail limits of the source.

- Fourteen tiles from Wi-Fi through Wallpaper come from the
  [Apple Developer dark Appearance screenshot](https://docs-assets.developer.apple.com/published/340c20771b2221268fb5f3b2cc0130a9/supporting-dark-mode-in-your-interface-2%402x.png).
  The window and the icon style are both dark.
- Lock Screen uses the dark padlock and four dots from the 40 px Tahoe
  sidebar crop. Siri and the standard clock come from the Menu Bar pane.
  See [Stephen Hackett’s Tahoe screenshot library](https://512pixels.net/projects/aqua-screenshot-library/macos-26-tahoe/).
  These captures do not establish a particular 26.x patch level.
- Atlases 11 and 12 contain generated dark adaptations based on sidebar,
  General and Menu Bar references, including the outlined hand of the trackpad
  and the separate speaker and notification bell. They are approximations.
- Atlas 14 contains the earlier violet and current graphite Dynamic Island tiles in cells 0 and 1.
  Both use three cyan audio bars and a green status dot. The dark capsule
  has a lavender rim to separate it from the graphite background. The
  other selected cells reconcile different symbols across themes in the
  sidebar, subpages and Menu Bar. Exports use the existing dark Energy
  tile's alpha mask, with an 8 px transparent inset.
- Atlases 9 and 10 retain earlier Quickintosh-specific controls.
  Atlases 6–8 retain earlier standard tiles and the account placeholder.
  Cells use zero-based reading order with four columns except for atlas 8,
  which has two.

Menu Bar rows choose their icon in `shell/src/ui/settings/pages/TopBarPage.qml`. Add
both PNGs for each new setting. Dark
uses the authored PNG without a brightness filter. Clear and Tinted use the
same dark source for their monochrome treatments.

## Validation

Run `tests/test_settings_icon_alpha.py` and `tests/test_settings_menu_icons.py` to check dimensions, alpha, hashes, contrast and mapping.
The private compositor test in `tests/test_settings_sidebar_icons_ui.py`
checks the catalog and all 29 Menu Bar options at six sizes and four scales. It exercises conditional rows and disabled controls. It captures both
toolbar themes at rest, hover, press and release, and exercises both directions.
