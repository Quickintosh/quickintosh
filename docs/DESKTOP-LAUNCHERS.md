# Desktop launchers

The Dock and application menu launch the same installed desktop entries. For a failing shortcut, verify both its `TryExec`/`Exec` and the application's startup output: an application crash can look like a broken shortcut.

For the local Spotify/Spicetify wrapper, `python3 tools/repair-spotify-launcher.py` preserves the wrapper and its theme while adding the tested Wayland startup options. It creates a backup in `~/.local/state/quickintosh/launcher-backups/` and refuses unknown wrapper formats. Reapply after regenerating that local wrapper if the flags are lost.

Desktop entries invoking `steam-run` require that package on PATH. Installing the existing package into a Nix profile also roots it against garbage collection; a symlink directly into the store does not. Retain the package in the host's declarative package list when using a managed profile.

An entry whose application was moved or removed needs its verified new location or a reinstall. Do not replace a missing game's launcher with its executable without checking the original launcher's environment and arguments.
