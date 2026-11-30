# Session routing review — 2026-11-30

The user-installed shell was updated to Quickintosh while the per-user
`rice-shell` wrapper still used a previous review checkout, previous command
names, and the host's old active-shell state. Updating only global shortcuts
left actions such as Super+L, Super+I and Super+C routed to another instance.

`scripts/install-session-router.py` now installs the current router and brightness
helper, pins its Quickintosh command to an existing package, creates a private
manifest/state directory, and configures the user service to use the same state.
It also migrates the known global shortcut targets and removes the three
redundant QuickShot shortcuts. It does not rebuild or switch the system.

The password PAM policy must already exist. The installer accepts its service
name explicitly, and passes it through the supported shell environment setting.
This session still has the previous system-generated policy names; pointing to
those existing policies retains the system's authentication stack until a NixOS
rebuild installs the new policy names. No policy is weakened or replaced.

Two obsolete settings instances were closed. Missing theme, emoji, dock and
settings state was restored from the previous namespace without overwriting
existing destination files. The current settings and wallpaper pages report
loaded=true and an empty error field.

Additional fixes: brightness actions now use the shared backlight/DDC helper,
and Quickintosh's DPMS action uses the Lua Hyprland dispatcher syntax.

Validation:

- 30 existing router tests passed.
- All 36 Quickintosh IPC action targets match handlers exported by the live shell.
- Control center, notifications, bar, dock, DND, keep-awake and theme toggled
  successfully and returned to their previous state.
- 12 rapid control-center toggles kept the same shell process responsive.
- Spotlight and capture global dispatchers responded; capture worker became ready.
- Settings and wallpaper pages opened in the current settings instance without errors.
- Hyprland reported no configuration errors; Nix module parsed successfully.
- PAM policy existence, referenced module paths and service environment were checked.
  Password authentication was not exercised, since the user's password is not available.

A Qt Quick crash occurred during the initial session transition/opening of the
control center. Recovery restored the shell. The stack points to
`QQuickItemPrivate::addToDirtyList`; the subsequent rapid-toggle test did not
reproduce it. This is an observed runtime failure, not a proven fixed Qt bug.

Repository checks: application commits belong to `Quickintosh/quickintosh` on
main. The separate root Pages repository contains the requested generated site
and preview changes. Its main branch was pulled and already current.
