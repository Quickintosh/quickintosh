# Logo

Settings → Appearance → Logo selects the logo of the menu bar and of the startup
screen: Apple, Claude Code, ChatGPT, Gemini, Linux, a text or symbol, or a custom
image. The Menu Bar page keeps only its visibility and size.

A custom image is PNG, WebP, JPEG or SVG, up to 512 × 512 pixels, preferably with a
transparent background. `tools/logo-import.py` checks it before anything changes:

- if either side is larger than 512 pixels, it is refused and the current logo stays;
- a smaller image is enlarged until it fills 512 × 512, keeping its proportions;
- an opaque image switches the color to the original colors, because a single color
  would turn it into a plain square.

The accepted copy is stored in `~/.config/quickintosh/logo`, named after its content,
so the original file can be moved or deleted.

Logo color follows the menu bar text, keeps the original colors, or uses a chosen
color. Apple, ChatGPT and Linux are single-color marks, so "original" follows the
text. The startup screen is black: following colors, and custom colors too dark to be
seen there, become white.

`components/logo` draws both places. It must not import shell services: the startup
screen runs before the shell and only reads `shell-config.json`. A missing or broken
image shows the Apple logo.

Tests: `tests/test_logo_import.py`, `tests/test_logo_catalog.cjs` and
`tests/test_custom_logo_ui.py`. The last one needs a built shell
(`QUICKINTOSH_TEST_SOURCE`), runs in a private headless compositor and checks pixels.
