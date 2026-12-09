# macOS-inspired settings icon family

Original AI-generated PNG artwork, authored as a consistent family using the Apple HIG and generate-icons design guidance. Sidebar: colored continuous-corner tiles with simple white pictograms; Control Center: white template-style symbols. No mixed Linux theme artwork or font glyph replacements. Source atlases are retained for review. Each shipping PNG is extracted from generated artwork, never drawn by application code.

Sidebar assets: 256 px with a nominal 240px tile and transparent filtering margin, rendered at the configured 19/23/27 px. Control symbols: 128 px, rendered at 24 px. Preserve transparent padding, use smooth sampling and mipmaps. Inspect at the actual display sizes before accepting changes.

## Sidebar edge coverage

The sidebar's original PNGs contained disconnected atlas noise and touched the
texture boundaries. Loading them into a 64px texture could expose a hard edge
when downsampled. The normalization pass isolates the existing tile silhouette,
removes stray alpha, extends valid edge colors into the antialias band and adds
transparent margin. It keeps the reviewed symbols, including the unoutlined
island pill and the opposite-facing Control Center switches. No symbols, tile
paths or replacement SVGs are drawn by the cleanup tool.

`SettingsSidebarIcon` keeps the nominal optical size by compensating for that
margin. It uses DPI-aware PNG decoding, smooth sampling and mipmaps without
another masking layer. The icon remains inside the existing row's safe area.
`sidebar-alpha-provenance.json` records original/output hashes; run
`tools/normalize-settings-icon-alpha.py` only on the original files, never on
already-normalized assets. Its Pillow/NumPy/SciPy dependencies are development
tools, not new runtime requirements.

Validation: `tests/test_settings_icon_alpha.py` checks all 48 shipping PNGs;
`tests/test_settings_sidebar_icons_ui.py` captures their three configured sizes
at 100/125/150/200% and checks four-sided clearance. It also loads the real
Settings window and exercises hover, selection and navigation. Tests use a
private compositor and HOME; captures are not embedded in the repository.
