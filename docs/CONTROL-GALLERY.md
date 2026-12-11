# Control gallery and Launchpad categories

The control editor shares the widget gallery's glass material and the common
TahoeButton confirmation style (white label, centered 1.015 hover scale over
180ms; reduced motion honored). Sidebar category artwork and all 25 control
previews use normalized RGBA PNGs. Each action has a semantic glyph; raw control
IDs, native drag MIME data and saved control positions remain unchanged.
GalleryMaterial provides glass surfaces with a subtle theme tint; solid neutral
Settings colors are used only with glass disabled, Reduce Transparency, or modes
that disable the material. The root, sidebar and previews do not stack opaque
fills over the glass. GallerySearchField opts the control and widget searches
into transparent backgrounds while retaining their borders and focus styling;
unrelated text fields keep their existing styling.

Gallery and appearance-panel glass rims opt into 2x raster sampling through `BoxGlass.rasterScale`.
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

The floating editor's GlassBackdrop resolves its compositor client by own PID
and exact title, uses live FramePacer geometry when available, and excludes its
own process from capture. Anchored panels retain the original geometry path.
The private test verifies both moved origins without relying on Wayland's
unavailable application-global window coordinates. Real native compositor
refraction on another GPU is outside the headless Sway test.

The editor has no divider above its footer. Native window dragging is available
from the main top gutter, the sidebar's empty header and the footer hint, with
open/closed-hand cursors; controls, search, scrolling and Done retain their own
input. The content starts 32px below the upper edge, clear of the 28px drag gutter.
The GUI test sends native Wayland pointer presses and verifies real compositor
window displacement for all three handles, as well as control drag-and-drop.

Both control and widget editors instantiate GalleryScrollBar. It retains the
widget editor's 12px interaction track, 5px idle thumb, 8px hovered/pressed thumb,
rounded ends, 55% active opacity, animated width/fade and 8% minimum thumb length.
The control view keeps its content/footer separation and the widget view keeps
its existing viewport anchors/gutter. Native GUI checks exercise hover, wheel,
thumb dragging and shrinking after pointer exit at 100/200%.

The phone and capture action hints reuse the Dock's rounded tooltip, with a
450ms hover delay, screen-edge clamping and placement above the control when
there is no room below. They never take keyboard focus. KDE Connect launch
errors expire after six seconds, can be dismissed by clicking the notice, and
are cleared when the Control Center closes. The timer PNG keeps its original
padding and two hands, with stroke weight matched to the stopwatch artwork.
