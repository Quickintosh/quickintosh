# Desktop launchers

The Dock and application menu launch the same installed desktop entries. For a failing shortcut, verify both its `TryExec`/`Exec` and the application's startup output: an application crash can look like a broken shortcut.

For the local Spotify/Spicetify wrapper, `python3 tools/repair-spotify-launcher.py` preserves the wrapper and its theme while adding the tested Wayland startup options. It creates a backup in `~/.local/state/quickintosh/launcher-backups/` and refuses unknown wrapper formats. Reapply after regenerating that local wrapper if the flags are lost.

Desktop entries invoking `steam-run` require that package on PATH. Installing the existing package into a Nix profile also roots it against garbage collection; a symlink directly into the store does not. Retain the package in the host's declarative package list when using a managed profile.

An entry whose application was moved or removed needs its verified new location or a reinstall. Do not replace a missing game's launcher with its executable without checking the original launcher's environment and arguments.

## Invisible X11 applications

A browser reporting “Opening in existing browser session” without a mapped Hyprland window can be connected to the wrong X server. Inspect `ss -xlpn` and the owners of `/tmp/.X11-unix/X*`; check for orphaned Xvfb processes before modifying browser profiles or disabling graphics acceleration. Preserve the live compositor and its Xwayland process. Never replace or rename their sockets during visual tests. Prefer the private nested Wayland test harness; an Xvfb harness must use a separate unused display and clean up its process on exit.

For an installed Flatpak Chromium, `tools/chromium-flatpak` is the portable command shim. It avoids references to a specific unrooted Nix Store build. Local desktop entries continue to preserve their own arguments and VPN routing.
