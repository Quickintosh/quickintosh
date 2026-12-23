# Quickintosh

A Linux desktop on Hyprland: a shell that draws the interface, native components beside it, and an installer for several distributions.

## Language

### The desktop

**Shell**:
The program that draws the desktop: menu bar, **Island**, **Dock**, widgets, panels and lock screen. Settings is a second process built from the same sources.
_Avoid_: rice, theme

**Island**:
The capsule at the top of the screen that shows what is happening now.
_Avoid_: rosa, notch, droppy (names that survive in saved settings and paths)

**Classic island**:
The earlier and simpler island, still selectable in Settings in place of the **Island**.

**Kind**:
The one subject the **Island** shows at a moment, such as a call, a timer or media. Kinds have a fixed order of priority.

**Flash**:
A **Kind** that appears for a moment after an event and then leaves, such as a volume change.
_Avoid_: toast, OSD

**Activity**:
What a **Kind** has to show: its title, picture, progress and actions. It has a compact and an expanded presentation.
_Avoid_: card, live activity

**Shelf**:
The **Island** opened into pages of modules, with a tray for files.
_Avoid_: dashboard

**Dock**:
The bar of applications at the edge of the screen, with its stacks and menus.
_Avoid_: tahoedock (its folder)

**Control Center**:
The panel of quick controls opened from the menu bar. The user chooses and arranges its **Controls**.

**Control**:
One item of the **Control Center**, offered by the control gallery.
_Avoid_: extra, tile (a tile is only how a control is drawn)

**QuickGaming**:
The full-screen mode for games and controllers.
_Avoid_: gaming screen, game mode (the separate switch that turns desktop effects off)

**Quick Look**:
The preview of a file without opening it.

**Quickshot**:
The screenshot and recording tool.
_Avoid_: capture

**Glass**:
The translucent material drawn by the compositor from what is behind a surface.
_Avoid_: blur

### Delivery

**Bundle**:
The complete built desktop that the installer puts on a distribution that is not NixOS.

**Launcher**:
The `quickintosh` command of the **Bundle**, which prepares the environment and starts the session.
_Avoid_: LauncherState (that is the application launcher inside the shell)

**Private desktop**:
A compositor with its own home, runtime directory and bus where a test runs, out of sight of the user's session.
_Avoid_: nested session
