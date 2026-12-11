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

The control editor now uses the same masked layer-shell overlay architecture as
Edit Widgets, rather than a compositor-tiled native window. Its centered panel
is at most 820x600 logical pixels and shrinks to the screen with outer margins.
Only Done is shown for dismissal (Escape also works); there are no traffic lights.
The main top gutter, empty sidebar header and footer hint move the panel within
the screen bounds. Search, scrolling and control clicks retain their own input.
GlassBackdrop follows the anchored overlay geometry and excludes the shell PID.
`tests/test_control_gallery_overlay_ui.py` checks the exact compiled panel in a
private compositor: bounded size, mask, absence of traffic lights, actual pointer
drag and Done dismissal in three languages at 100/200%.

Both control and widget editors instantiate GalleryScrollBar. It retains the
widget editor's 12px interaction track, 5px idle thumb, 8px hovered/pressed thumb,
rounded ends, 55% active opacity, animated width/fade and 8% minimum thumb length.
The control view keeps its content/footer separation and the widget view keeps
its existing viewport anchors/gutter. Native GUI checks exercise hover, wheel,
thumb dragging and shrinking after pointer exit at 100/200%.

The region capture action hint reuses the Dock's rounded tooltip, with a
450ms hover delay, screen-edge clamping and placement above the control when
there is no room below. When clamping shifts the balloon horizontally, its
pointer remains aimed at the control center, clear of the rounded corners.
They never take keyboard focus. KDE Connect launch
errors expire after six seconds, can be dismissed by clicking the notice, and
are cleared when the Control Center closes. The timer PNG keeps its original
padding and two hands, with stroke weight matched to the stopwatch artwork.

Control Center transport buttons use MprisState for the selected player, and the
play/pause glyph follows native MPRIS change signals instead of polling status
every three seconds. Both compact and expanded controls use the same actions.
The private playback UI regression clicks the real compact button against a
real test MPRIS service and checks pause/resume glyph latency at 100/200%.

The Control Center artwork identifies the active producing application using
the island application registry/icon resolver. It does not use website favicons
or track covers; title/artist use the same active MPRIS player and update on
signals. Player disappearance clears the icon and metadata. The private test
provides different app/track PNGs to verify the app icon wins in the rendered card.

The compact application icon renders directly into its 52x52 slot, without the
PlayerArt album-cover mask, border or placeholder layers. Raster requests use
twice display resolution; the original application PNG artwork is preserved.

All shared media surfaces now resolve missing cover art through the producing
application for both browser and native players. Native covers and discovered
video thumbnails retain priority in expanded players and media widgets. The
lock-screen player uses its own selected player, including app fallback after a
cover load error, without borrowing artwork from another player. Private QA
instantiates MacNowPlaying without engaging the host lock/authentication flow.

The phone and full-monitor capture buttons intentionally have no hover balloon.
Phone launch failures still appear in the dismissible six-second notice below.
Full-monitor capture uses the single-monitor PNG rather than overlapping displays.

The monitor capture button opens monitorEdit: the same capture editor with the
whole monitor initially selected and crop/annotation tools available. Clipboard
and disk writes happen only on confirmation. Global quick-fullscreen shortcuts
retain their immediate-capture behavior. The monitor PNG uses a heavier stroke.
