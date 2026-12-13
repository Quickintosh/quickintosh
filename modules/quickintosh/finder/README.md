# Finder presentation in Quickintosh

The file manager remains Nautilus. `overlay.py` modifies only the content
AdwToolbarView in its GtkBuilder resource, allowing files to scroll behind the
toolbar. The Quickintosh Finder wrapper loads this resource through GLib's
`G_RESOURCE_OVERLAYS`; the distribution's Nautilus binary is unchanged.

`../finder-glass.css` is appended to the rice-managed GTK 4 stylesheet. It keeps
the file view opaque, paints the frame outside the rounded sidebar opaque,
and applies native backdrop blur to the sidebar and floating toolbar controls.
Nested path buttons are transparent so they do not stack opaque layers.
The title-bar controls retain the Finder integration for minimize and restore.
CSS is restored by the existing desktop-profile snapshot when leaving Quickintosh.

GTK's backdrop blur alone cannot implement optical refraction. The Quickintosh
compositor explicitly enables HyprGlass on Nautilus and selects the dedicated
`quickintosh-finder` material, inheriting the native `pomme` optics. It samples
and refracts the real scene behind the window; GTK's opaque file view and neutral
frame cover that sample, while the sidebar's alpha reveals it. The regular
window remains the input target. Without the HyprGlass plugin, GTK translucency
and blur remain a fallback, not an equivalent optical material. No screenshot
polling, injected input or client-side file-manager replacement is used.

The dedicated default uses blur strength 1.8 (21.6px before the native blur's
downscaling), retaining refraction strength 2 and the same translucent GTK
material. A 0.65 blur left background text as horizontal bands. Native captures
on dark/light text and after resize measure over 95% less row-to-row variation
with the new default; file-area pixels remain unchanged. Explicit user-wide
window material overrides still take precedence.

`tests/test_finder_optics_ui.py` uses an actual private native Finder over a
high-contrast background. It compares zero and nonzero refraction with identical
blur: changed pixels remain inside the translucent sidebar, and the opaque file
area is byte-for-byte unchanged. Its shader-disabled control distinguishes the
compositor contribution from GTK blur. Test captures, rather than CSS names or
alpha alone, establish the optical path.

References:
- https://docs.gtk.org/gio/struct.Resource.html#overlays
- https://gnome.pages.gitlab.gnome.org/libadwaita/doc/1.9/method.ToolbarView.set_extend_content_to_top_edge.html

The sidebar material is inset by 6 px with four 20 px rounded corners. A neutral
spread shadow fills the gutter without painting over the translucent pane.
The file view's drop target uses an inset rounded accent outline, overriding
the theme's universal square orange shadow. Individual file targets retain their
native drag semantics. The Icon Size actions are independent square buttons
with 6 px between their painted bounds and inset focus outlines.

The outer sidebar frame retains its 6px inset. Three offset fills stop
at the glass edge, flush with the content. The upper/lower copies fill the rounded corner wedges; none covers
the first pixels of a location banner. The Trash banner therefore reaches its
actual content boundary without changing its button placement or toolbar height.

GTK 4.22 can retain a tiny stale path-bar glyph during navigation when launched
through the native graphics wrapper with the compositor's animated glass. A
host reproduction through Super+Z distinguished this from label overflow:
clipping the caption and switching Vulkan to GL both retained the artifact,
while `GSK_DEBUG=full-redraw` removed it in the same transition. The Finder
wrapper therefore requests complete damage for already-scheduled frames. It
does not continuously render, remove glass, switch renderer or hide path controls.
After the first native renderer is realized, `theme-live.c` restores the original
`GSK_DEBUG` environment, including an unset value, so launched applications do
not inherit the workaround. GSK retains its cached flags within Finder.

`tests/test_finder_layout_ui.py` launches the actual bundled Nautilus on an
explicit private compositor with a temporary HOME and session bus. It measures
the sidebar gutter and both zoom buttons, invokes the real zoom actions and
captures GTK's drop-active rendering. The drop-state capture is not a physical
mouse drag or a file-transfer test.

The green titlebar button dispatches a maximize/restore request using the actual
compositor mode, independently of GTK's maximized hint for floating clients.
The helper resolves the owning PID and title, uses the active matching client
only to disambiguate same-title windows, and refuses ambiguous or missing
clients. It requests `maximized`, preserving panel/Dock workarea reservations.
GTK action rebinding and sensitivity changes cannot detach the custom handler.
Private GTK tests cover repeated green toggles, geometry restoration and yellow
minimization at 100/200%; no host Finder windows are opened for GUI validation.
