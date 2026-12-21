# Logo

Choose Mac, Quickintosh, Linux or a custom image in **Settings → Desktop & Dock → Logo**.
The size slider adjusts the menu bar logo from 12 to 28 pixels (20 for Linux).
The startup screen uses the same artwork at its own size. The Menu Bar page
controls visibility and links to Desktop & Dock.
Mac is the default. Older Apple selections use the same icon. When a saved
Dock pin changes from Filer to Finder, the previous default Quickintosh logo
also changes to Mac if it follows the text color and has no saved image.
You can select Quickintosh again after upgrading.

A custom image is PNG, WebP, JPEG or SVG, up to 512 × 512 pixels, preferably with a
transparent background. `tools/logo-import.py` checks it before anything changes:

- if either side is larger than 512 pixels, it is refused and the current logo stays;
- a smaller image is enlarged until it fills 512 × 512, keeping its proportions;
- an opaque image switches the color to the original colors, because a single color
  would turn it into a plain square.

The accepted copy is stored in `~/.config/quickintosh/logo`, named after its content,
so the original file can be moved or deleted.

Logo color follows the menu bar text, keeps the original colors, or uses a chosen
color. Mac, Quickintosh and Linux are single-color marks, so "original" follows the
text. The startup screen is black: following colors, and custom colors too dark to be
seen there, become white.

`components/logo` draws both places. It must not import shell services: the startup
screen runs before the shell and only reads `shell-config.json`. A missing or broken
image shows the Mac logo.

Tests: `tests/test_logo_import.py`, `tests/test_logo_catalog.cjs` and
`tests/test_custom_logo_ui.py`. The last one needs a built shell
(`QUICKINTOSH_TEST_SOURCE`), runs in a private headless compositor and checks pixels.
