# Icon raster quality

The PNG artwork, geometry, optical offsets, tint colors and glass are unchanged.
The early `icon-raster-quality.py ROOT` invocation handles shared CFVI/clip
sampling and retains the existing lock pass. The independent, idempotent
`icon-raster-quality.py ROOT --late` invocation must run after the last status,
settings-PNG and localization integrations (before the final shader/build checks).
It only revises icon images inside statusarea, BarLogo and TintedIcon. It excludes
Spotlight backgrounds, Finder, ShelfIcon, ShelfMedia and menu-actions.

Diagnosis: the reviewed menu PNGs are 256px with transparent gutters; their
source alpha already has antialiasing. Tray IconImage, however, decodes to its
logical size by default (16px even at 200%). A later tint cannot restore that
lost detail. TrayIcon now decodes to twice physical size and gives its tint layer
a matching physical texture. Shared clip textures use Qt's effective window DPR
and a twofold sampling budget; the CFVI tint budget follows physical DPR too.
Existing vector/mask multisampling is preserved; MSAA cannot fix aliased PNG
texels. PNG images retain mipmaps and smooth sampling. Tint layers use smooth
sampling **without** mipmaps: intermediate mipmaps changed the apparent stroke
weight during visual QA. The late pass never reduces the previous 64px menu
tint texture, increasing it to ceil(3 * logical size * DPR) where needed.
Existing sourceClipRect/sourceSize coordinates remain intact.

Private QA command (Pillow Python environment required):

```sh
python3 modules/quickintosh/rasterquality/render_matrix.py \
  --source /path/to/assembled-source \
  --qs /path/to/bundled/qs \
  --sway /path/to/sway \
  --output /tmp/quickintosh-rasterquality-review
```

The runner uses a private headless GPU compositor, HOME, XDG directories and
unconnected session/system D-Bus addresses. It never attaches to the host
Wayland display. It captures real menubar Image blocks, TrayIcon,
SettingsSidebarIcon, CFVI and CFClippingRect at 100/125/150/200%, dark/light,
including fractional positions and a 1.25x control transform.
`result.json` records actual DPR, decode and texture sizes; `comparison.png`
contains the 16 before/after captures. Use an older assembled source for the
baseline; a new bundle may already include TrayIcon's fix.

Validation on 2026-12-10: 16 GPU render cases passed and were visually inspected.
Tray PNG decoding changed from 16/16/16/16px to 32/40/48/64px; a 16px menubar tint
uses 64/64/72/96px textures. Monochrome tinting and colored artwork classification
passed. The five parser/regression tests cover repeatability, nested QML,
source crop preservation, icon-only changes and symlink isolation. The sidebar
renderer needed no change. This fixture does not validate complete Control
Center interaction, compositor Liquid Glass, physical monitor switching or host
activation; legacy vector artwork is sampled, not replaced or redrawn.
