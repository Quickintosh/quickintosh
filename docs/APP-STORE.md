# App Store

Open **App Store** from the Dock, Launchpad or Spotlight, or run
`quickintosh-app-store`. It installs, updates and removes Flatpak apps from
[Flathub](https://flathub.org). New accounts get it in the Dock; an existing Dock
is never changed, so pin it yourself after updating.

It does not manage pacman, AUR or Nix packages, or update Quickintosh. Flathub
includes apps packaged by volunteers: the checkmark identifies those published by
their verified developer.

## Browsing the store

The sidebar includes search, Discover, Arcade, Create, Work, Play, Develop,
Categories and Updates. The account button opens the installed library. On
narrow windows the toolbar opens the sidebar and search. Explore is still
available in the main menu. Arcade is a selection of Linux games available
from the configured catalogue. It does not connect to Apple Arcade.

Opening the main menu with a pointer leaves the first item unmarked.
Tab and the arrow keys show keyboard focus. In a full category, **Show More**
adds the next set of apps without returning to the top.

Select an app to see its permissions, release notes and screenshots when
provided. Share copies the Flathub URL or the appstream URI. Open Preferences
from the main menu for automatic updates, notifications and content filters.
The store uses the shell language on launch. Light, dark, glass tint and
Reduce Transparency are applied to the running window. Buttons, links, the
selected page and keyboard focus follow the accent in Settings → Appearance.
Choose Wallpaper there to follow wallpaper changes. Filled actions keep the
selected color, with contrasting labels. Standalone text adapts to the surface
when needed for legibility. High contrast retains the toolkit's colors.

Descriptions and release notes use the translations supplied by each publisher.

## Choosing icons

In **Settings → Appearance → Icon & widget style**, choose an image separately
for Apps (menu and Spotlight controls) or App Store (Dock, launcher and the
store's About dialog). The same importer as Logo saves a local PNG copy.
Use PNG, JPEG or WebP up to 512 × 512 pixels, or SVG. Imported images retain
their colors across appearances. Reopen the store to update its About dialog.
**Restore icon** brings back the Quickintosh artwork and automatic theme changes.
The old classic icon preference is ignored.

## How it is built

The store is [Bazaar](https://gitlab.gnome.org/World/bazaar) 0.10.1
(GPL-3.0-or-later), built from source with a build-checked adaptation in
`modules/quickintosh/app-store`:

- `brand.py` changes the product name, in every translation, and the icon. The
  About window still credits Bazaar, and its donation links are untouched. If an
  update moves an edited line the build stops instead of losing the change.
- With Flathub configured for both the system and the account, installs go to the
  account. They need no administrator password.
- `launch.py` adds Flathub to the account when missing, using the bundled
  `flathub.flatpakrepo` with its signing key. Existing remotes are preserved.
- `tahoe/adapt.py` patches the pinned Blueprint templates. The sidebar,
  catalogue and details reuse Bazaar's filtered entry groups, search, download
  actions, updates and settings. The build fails on changed template anchors.
- `tahoe/material.c` watches shell preferences. The GTK style and PNG window
  controls come from the bundled theme. `tahoe/minimize.py` checks the focused
  window's class, PID and address before asking the shell to minimize it.
- `app-store.css` is scoped to the store window.

It uses the nixpkgs revision locked for Hyprland. Built against the older libraries
in the desktop's own nixpkgs, 0.10.1 compiles but crashes on launch. Once that
input is updated, `storePkgs` can be replaced with `pkgs`, which also removes the
duplicated libraries (about 635 MB unpacked).

## Flatpak on each distribution

The installer provides Flatpak on Arch, CachyOS and EndeavourOS. On NixOS it is
enabled by `arch/session.nix` (one-command installer) or `nix/module.nix` (flake).

## Validation

`python3 tests/test_app_store.py` covers naming, translations, Flathub setup, icon
resolution, Dock defaults and stylesheet scope. With a C compiler, pkg-config,
libadwaita and json-glib development files, it also checks the accent and contrast
logic without opening a window.

The Bazaar source is restored from a pinned Quickintosh cache archive and checked
against the original upstream source tree SHA-256. This avoids GNOME GitLab
HTTP 406 failures without changing the source version or bypassing verification.
The App Store is part of the shared installer and updater runtime on both platforms.
