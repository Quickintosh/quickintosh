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
through the shell's window manager. It attaches to Kitty, Alacritty, foot, footclient,
WezTerm and Konsole main windows, and to the applications chosen as described below. This
explicit list avoids adding a second header to arbitrary clients.
Kitty's own font, color scheme, shell and terminal contents remain independent.
The plugin checks the compositor ABI before attaching.

## Title bars for other applications

**Dock → right-click an application → Options → Show Title Bar** gives the windows
of that one application a title bar with its title, close, minimize and maximize.
It is meant for applications that draw no controls of their own; one that does
then shows both. The entry is missing for Finder, Settings, Calculator, Ardia and
Launchpad, which have their controls. For the terminals above it is their common switch.

The same plugin draws it: 30 logical pixels, the title in the centre, the window's
own corner radius. The bar is a tint in the system's appearance over the window's
Liquid Glass, strong enough to keep the title readable on any wallpaper. HyprGlass
normally leaves out a window that is fully opaque; with a title bar it draws the
glass for the bar alone, with the optics of the whole window. A window without
Liquid Glass gets the compositor's blur, and one that has neither a solid bar. All
bars are solid with reduced transparency or increased contrast, and when Liquid
Glass and Blur are both off in **Appearance → Rendering and widgets → Effects**.

Dragging the bar moves the window, a double-click maximizes it, and it hides in
fullscreen. The frame of a floating window keeps its size: the bar takes its height
from the content and returns it when it is switched off. A new window that would
open with its bar under the menu bar is moved below it.

The choice is stored for each application in `windows.titleBars` of
`~/.config/quickintosh/core/settings-preferences.json`, with the window classes it
covers. A class seen for the first time is added when such a window opens, so the
choice can be made before the application runs. Programs that share one class, such
as Electron applications started without a class of their own, share the choice.
X11 menus, tooltips and splash screens stay without a bar.

`tests/check_title_bar_glass_ui.py` compares the bars of an opaque and a translucent
client over black, white and coloured ground, and their contrast.

## Liquid Glass of one application

**Dock → right-click an application → Options → Liquid Glass** is checked for every
application. Without the check its windows, title bar included, show the
compositor's blur instead; opacity, shadow and corners stay. Every application with
windows has the entry, also Finder, Settings and Calculator.

The choice is stored like the title bars, in `windows.withoutGlass`. The plugin puts
HyprGlass's own tag `hyprglass_disabled` on the windows when they open, so they never
appear with glass first, and a reload of the configuration does not bring it back.
A material chosen under **Windows & Effects** for the same application is a separate
rule: **No glass** there stays in force, any other one yields to the Dock's choice.

## Windows stay below the menu bar

**Appearance → Advanced Settings → Windows & Effects → Window Management → Keep
windows below the menu bar** is on by default. The top of a window that is dragged,
or resized at its upper edge, stops at the menu bar, title bar included. The sides
and the lower edge stay free. With a hidden menu bar the edge of the screen is the
limit. The screen under the pointer decides, so a window can still be dragged to a
display above. Moving a window that is already under the bar brings it back. Tiled
windows, commands that place a window, and the Canvas mode are not limited.

`tests/check_title_bars_ui.py` runs both in a private Hyprland with a real pointer.

## Maximize state

An application's own maximize button asks for the opposite of what the application
believes, so it has to know the state. Hyprland 0.57 never tells X11 windows, and
ignores the request to restore a window that was maximized from outside, by the menu
bar or a shortcut. `quickintosh-terminal` closes both gaps on every change of the
state. A maximized window that is dragged is restored under the pointer, which keeps
hold of the same place in its header (`binds.drag_center_window = false`), and can be
maximized again at once. `tests/check_maximize_ui.py` covers every order of button,
zoom and drag for a Wayland and an X11 client with the installed configuration.
