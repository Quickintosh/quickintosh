# Shell lifecycle and launched applications

Super+H runs `rice-shell browser`, which reads the configured XDG default browser and launches its desktop entry without supplying a URL. It does not select a particular browser.

A user-created `quickintosh-session.service` must use `KillMode=process`. The shell launches independent GUI applications, and systemd's default `control-group` would also terminate those applications when the shell is toggled off. Install the supplied override for this optional service:

```sh
mkdir -p ~/.config/systemd/user/quickintosh-session.service.d
cp modules/rice/systemd/preserve-apps.conf ~/.config/systemd/user/quickintosh-session.service.d/
systemctl --user daemon-reload
```

This applies without restarting the service. Confirm with `systemctl --user show quickintosh-session.service -p KillMode`. Shell subprocesses must still handle their owner exiting; the override intentionally preserves independently launched applications.

Hyprland startup must use the same resolved `rice` launcher as its keybindings (`hl.exec_cmd(rice .. " start")`). A hardcoded system-generation router can launch an older source alongside the user service: Quickshell's `--no-duplicate` deduplicates a config path, not every generation of this rice. This was reproduced after reboot with one current service instance and one old store instance. Keep startup and interactive lifecycle management on the same router/service.

## Older installed generations

An older NixOS generation can restore its store-backed Hyprland configuration at boot, including the obsolete hardcoded startup command. Until a current system generation is installed, install the narrowly scoped migration:

```sh
./tools/install-startup-router-repair.sh
```

The user oneshot runs before `graphical-session-pre.target`. It replaces only the recognized legacy startup command and adds the existing user-router selection if missing. The store file stays unchanged; the configuration link is replaced atomically. Unknown configuration layouts are preserved. The selected user router must already exist. This is a compatibility migration, not a system rebuild or a second shell launcher.

Verify `systemctl --user status quickintosh-startup-router.service` and the shell processes after login. A separate `settings.qml` process is expected when Settings is open. The migration has been tested against a temporary legacy symlink and applied in the current session; a subsequent reboot still requires verification.

## Native application menus

The shell now owns `com.canonical.AppMenu.Registrar` and reads exported `com.canonical.dbusmenu` menus for the focused application process. Layout changes and actions use D-Bus events rather than polling. Applications that do not export menus keep the category fallback. The private-bus regression test covers registration, layout, invoking an action and switching focus. This does not make unexported GTK/Electron menus available automatically; runtime export support is still required. Multiple windows sharing one PID currently select the latest registration for that PID.

The Nix module also installs the boot migration service. Electron applications
need `libdbusmenu` in their dynamic library lookup path; the shell wrapper and
session environment supply only that library directory. Already running apps
retain their original environment and may need reopening before they export
menus. This was verified with a separate Motrix test profile: all five top-level
menus and the lazily populated Task actions were exported. Native submenus,
check marks and shortcut labels are preserved. Applications that do not support
the export protocol still use the category fallback.
