# Desktop launchers

The Dock and application menu launch the same installed desktop entries. For a failing shortcut, verify both its `TryExec`/`Exec` and the application's startup output: an application crash can look like a broken shortcut.

For the local Spotify/Spicetify wrapper, `python3 tools/repair-spotify-launcher.py` preserves the wrapper and its theme while adding the tested Wayland startup options. It creates a backup in `~/.local/state/quickintosh/launcher-backups/` and refuses unknown wrapper formats. Reapply after regenerating that local wrapper if the flags are lost.

Desktop entries invoking `steam-run` require that package on PATH. Installing the existing package into a Nix profile also roots it against garbage collection; a symlink directly into the store does not. Retain the package in the host's declarative package list when using a managed profile.

An entry whose application was moved or removed needs its verified new location or a reinstall. Do not replace a missing game's launcher with its executable without checking the original launcher's environment and arguments.

## Invisible X11 applications

A browser reporting “Opening in existing browser session” without a mapped Hyprland window can be connected to the wrong X server. Inspect `ss -xlpn` and the owners of `/tmp/.X11-unix/X*`; check for orphaned Xvfb processes before modifying browser profiles or disabling graphics acceleration. Preserve the live compositor and its Xwayland process. Never replace or rename their sockets during visual tests. Prefer the private nested Wayland test harness; an Xvfb harness must use a separate unused display and clean up its process on exit.

For an installed Flatpak Chromium, `tools/chromium-flatpak` is the portable command shim. It avoids references to a specific unrooted Nix Store build. Local desktop entries continue to preserve their own arguments and VPN routing.

## Browser screen sharing

Keep `XDG_SESSION_TYPE=wayland`, `XDG_CURRENT_DESKTOP=Hyprland` and `XDG_SESSION_DESKTOP=Hyprland` consistent in the compositor, shell launcher, user service and D-Bus/systemd activation environment. Missing session type was observed in the shell service even while `WAYLAND_DISPLAY` was present. Browser sharing showed only the application's picker and black output; no ScreenCast requests reached the portal. After correcting the environment and restarting the affected browser with session restoration, the user confirmed the system picker and working capture. Existing processes need restarting to inherit environment changes.

Current Chromium selects portal capture based on session type; the obsolete WebRTCPipeWireCapturer feature flag was removed upstream: [Chromium change](https://chromium.googlesource.com/chromium/src.git/+/0473ca3222965c8537240b7f4119a35bb6826d06%5E!/). Do not replace this environment fix with obsolete flags or restart PipeWire during calls.

The custom screen-share selector must quit when its FloatingWindow is closed. Otherwise its adapter keeps the portal waiting for a selection and subsequent requests can time out. Region selection intentionally hides the window, so it uses a separate state and returns to the picker on cancellation. The adapter bounds its wait and reaps its own child on termination. `tests/check_share_picker_lifecycle_ui.py` verifies three close/reopen and region-hide cycles in the private compositor.

## A sourced setup script shadowing `env`

A broad shortcut failure was reproduced with a shell setup file installed as executable `~/.local/bin/env`. Unlike GNU `env`, it sourced private shell settings and returned without executing its arguments. Entries starting with `env … application` therefore did nothing. The actual application's command could still work in a terminal. After restoring the executable, the user confirmed the affected shortcuts worked again.

`python3 tools/repair-env-command.py` handles that recognized setup-file format only. It moves the sourced setup to `~/.config/shell/environment.sh`, updates the shell startup references, and restores the standard command. Existing settings remain private and are never copied into the repository. Unknown overrides are preserved for review. `tests/test_env_command_repair.py` verifies argument execution, preservation of sourced settings and safe rejection of unknown overrides.
