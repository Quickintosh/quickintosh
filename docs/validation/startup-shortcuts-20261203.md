# Shortcuts restored by older NixOS generations

The running shell registered `quickintosh:spotlight`, `quickintosh:launchpad`
and `quickintosh:clipboard`, while the config restored by the installed NixOS
activation script still used `lickintosh:*`. Its custom-shortcut file path also
pointed to the old directory. The compositor parsed those bindings without a
syntax error, but their target application IDs were not registered.

The install-time migration handled this only once. Shared startup migration now
normalizes the recognized legacy shell IDs, the shortcut file location and the
obsolete stock restart binding. The canonical application switcher ID remains
`quickshell`; arbitrary application IDs and custom chords are preserved.
An old saved shortcut file is copied atomically only when the canonical file is
absent; a newer customization always wins. Immutable Nix store files are never
modified: a restored symlink is replaced by an owned migrated config.

`install-session-router.py` adds this existing helper as `ExecStartPre`, using the
persistent user router copy, so the currently installed package is protected at
every login without rebuilding the compositor or replacing the full config.
Future packaged shell starts use the same migration through their existing
browser/shortcut startup helper. No timer or background watcher is added.

Validation:

- Seven migration tests, including two simulated boot restorations of an old
  symlink, preservation of immutable input/custom shortcuts/other app IDs, and
  migration of saved shortcut customizations without overwriting newer values.
- Existing startup router regression test passed.
- Current desktop config was migrated and reloaded; all six referenced global
  shortcut targets matched the compositor's registered IDs.
- All 19 referenced local script paths existed.
- Persistent `ExecStartPre` verified in the user service; shell PID remained 1506.
- No host reboot or synthetic key injection into the live desktop was performed.

```sh
python3 -m unittest discover -s tests -p 'test_browser_bind.py'
python3 tests/test_startup_router_repair.py
```
