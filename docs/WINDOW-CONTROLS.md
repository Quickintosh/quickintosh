# Capture controls and native window controls

The Control Center crop button uses the existing region capture workflow. The
monitor button captures the monitor beneath the pointer through CaptureState;
it no longer starts recording. Both wait for the Control Center layer to finish
its normal exit before capture preparation. Cursor, clipboard and file preferences
remain owned by the capture pipeline. The phone button opens KDE Connect and
reports missing or failed launch attempts in the selected shell language.

Settings, Calculator, the control gallery and the installer share WindowControls.
Inactive windows use the grey MacTahoe PNG. Hover reveals the group symbols,
including the green restore artwork when maximized. Its green button maximizes the compositor workarea, retaining reserved bars, then
restores the normal geometry. It never requests exclusive fullscreen. Existing
MacTahoe PNG assets supply traffic-light artwork; keyboard focus has its own ring.
The widget editor is a layer panel without native traffic lights, not a native
maximizable window. Auxiliary color/About dialogs retain their existing controls.

Hyprland's xdg maximized hint is not its actual maximize state, and it ignores
native xdg minimize requests. The shared controller therefore uses the existing
GlassTracker client inventory and exact native addresses for acknowledged state,
resize, focus and maximize actions. Window-owned native bindings remain intact.
Normal sizing is clamped to the monitor workarea and quantized in Qt logical
pixels to avoid rounding past display edges at high scaling.

Minimizing first registers an on-demand restoration record, then unmaps the
window while retaining its object and content. The Dock merges these records
with its existing inventory and restores the exact owning process through IPC.
Restoration retains workspace, normal geometry and maximized state, including
the normal geometry to restore after unmaximizing. Activity Monitor uses the
same registry with its own user-only Qt local socket. No additional daemon runs.
Records live in XDG_STATE_HOME/quickintosh/window-controls and are validated
against process start time, UID, boot and graphical session before use.

Regression coverage includes private nested Hyprland tests of shared controls,
correct window targeting, workarea reservations, geometry, Dock restoration,
keyboard activation, Calculator modes and scrolling, Activity Monitor controls,
and native Finder maximize/restore. The Qt/GTK tests include multiple scale factors.
Physical phone pairing and behavior on other machines require target-device testing.

## Windowed zoom for Quickintosh apps

On the bundled Hyprland 0.57 desktop, the contour plugin keeps the main
windows of Settings, Finder, Activity Monitor, App Store and the
installer in maximize mode for both zoom and fullscreen. The bundled App Store
is identified by its Bazaar app ID and initial title. Other Bazaar windows,
media viewers and unrelated apps retain their usual fullscreen behavior.
It leaves at least 15 logical pixels on each side and 10 above and below
inside the usable monitor area. Existing gaps count toward these distances.
The apps keep their headers and all four rounded corners. The green button,
header double-click, Zoom, F11 and the desktop shortcuts share the same
restore rectangle. Transient dialogs and file choosers retain native behavior.
Calculator rejects zoom and fullscreen requests to keep its mode-specific size. The history
button, View menu and Ctrl+H still toggle history independently of zoom.

Run `tests/test_windowed_zoom_ui.py` on a fresh private Hyprland display with
the private runtime, display, instance, Quickshell and bundle variables listed
in the test. Pass `--contour` to the GTK maximize fixture for the bundled
behavior. Without the plugin that fixture checks native maximize.

## Kitty

**Appearance → Advanced Settings → Windows & Effects → Terminal** controls the
native Kitty title bar. The bar follows the system appearance, including
scheduled light and dark transitions. Its default height is 30 logical pixels.
Choose the current title beside a folder icon, a fixed Kitty label or no title.
Height, opacity, corner radius, blur, Liquid Glass and double-click zoom are
independent preferences. By default the title bar is a light tint over the
window's own Liquid Glass, which HyprGlass draws up through the title, so it
shares the body's blur, refraction and rim. With Liquid Glass off, the title
uses the compositor blur. Raise the opacity for a solid title bar. Reducing
transparency or raising contrast makes the title bar opaque.
The Terminal reset restores its own defaults.

The bundled Hyprland decoration reserves space above the client. It uses the
same PNG controls as the desktop, hides in fullscreen, and routes minimization
through the shell's window manager. It attaches to Kitty, Alacritty, foot, footclient, WezTerm and Konsole main windows. This explicit list avoids adding a second header to arbitrary clients.
Kitty's own font, color scheme, shell and terminal contents remain independent.
The plugin checks the compositor ABI before attaching.
