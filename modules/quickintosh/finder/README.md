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

GTK's backdrop blur, tint and highlights approximate glass, but do not implement
the Quickshell shader's optical refraction. No screenshot polling, injected
input, client-side file-manager replacement or binary patching is used.

References:
- https://docs.gtk.org/gio/struct.Resource.html#overlays
- https://gnome.pages.gitlab.gnome.org/libadwaita/doc/1.9/method.ToolbarView.set_extend_content_to_top_edge.html

The sidebar material is inset by 6 px with four 20 px rounded corners. A neutral
spread shadow fills the gutter without painting over the translucent pane.
The file view's drop target uses an inset rounded accent outline, overriding
the theme's universal square orange shadow. Individual file targets retain their
native drag semantics. The Icon Size actions are independent square buttons
with 6 px between their painted bounds and inset focus outlines.

`tests/test_finder_layout_ui.py` launches the actual bundled Nautilus on an
explicit private compositor with a temporary HOME and session bus. It measures
the sidebar gutter and both zoom buttons, invokes the real zoom actions and
captures GTK's drop-active rendering. The drop-state capture is not a physical
mouse drag or a file-transfer test.
