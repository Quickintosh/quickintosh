# Ardia global menu adapter

Adds six Quickintosh menu groups for the Linux Ardia app IDs `ardia` and
`dev.ardia.Ardia`. Browser actions invoke the user's installed
`~/.local/bin/ardia run <command>` against its last focused window. Edit actions
use the existing menu shortcut dispatcher. No browser binary changes are needed.

This is a Quickintosh integration, not a DBusMenu export or a live copy of
Ardia's macOS menu tree. The Linux release currently rejects `menus.bar`.
Menu availability is not dynamically synchronized with page permissions, tab
history or private-window policy; the Ardia CLI enforces its own command policy.

`integrate.py ROOT` installs the singleton and exact app-ID routing idempotently.
`modules/rice.nix` applies it after the calculator menus during source assembly.

Validated on 2026-11-28: all 27 command-backed entries exist in the running Ardia
catalog; integration applied twice without duplication; six groups instantiate
in an isolated offscreen Quickshell QML fixture. The active bar loaded the module,
answered `rice status` with `ready`, and a cropped desktop capture confirmed the
six groups beside Ardia. `zoomReset` returned `ok` through the command API.
Individual menu clicks and page-dependent enabled states were not exhaustively
tested. The active source was copied from its immutable Nix source and switched
through the existing active-review symlink; the previous source path is recorded
in `ardia-menu-original-source.txt` beside that deployed copy.
