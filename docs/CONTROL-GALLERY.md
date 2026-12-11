# Control gallery and Launchpad categories

The control editor shares Settings' light/dark neutral palette and the common
TahoeButton confirmation style (white label, centered 1.015 hover scale over
180ms; reduced motion honored). Sidebar category artwork and all 25 control
previews use normalized RGBA PNGs. Each action has a semantic glyph; raw control
IDs, native drag MIME data and saved control positions remain unchanged.

Gallery-only glass rims opt into 2x raster sampling through `BoxGlass.rasterScale`.
Existing glass callers retain the default scale. Rounded Qt surfaces use
antialiasing and preview labels wrap or fit within their available width.

Launchpad's category strip accepts wheel and high-resolution finger scrolling
through axis-specific wheel handlers and per-pill forwarding, preserving click,
horizontal drag and normal vertical
app-list scrolling. Presentation is translated without translating filter IDs.

`tests/test_control_gallery_ui.py` uses private HOME, D-Bus and headless Sway.
It checks three languages, two themes and 100/125/150/200% scales, real Wayland
wheel/finger/drag input, search/filter/click behavior, PNG loading, label fit,
confirmation motion and a native control drag against the unchanged production
drop contract and ControlCatalog layout commit. Physical mouse/touchpad hardware
and audio/Bluetooth device actions are not exercised by this test.
