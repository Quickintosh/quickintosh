# Quickintosh: installation and development notes

For an Arch installation request, read `docs/ARCH.md`, `arch/README.md` and the installer before changing the host. The Arch method is pacman host prerequisites plus the pinned Nix bundle; do not run nixos-rebuild on Arch or invent a native AUR install path.

Run diagnosis first. Use the normal user's home, the isolated session/config and the installer's backups. Never run the user activation as root, overwrite the existing Hyprland config, replace a bootloader, force pacman conflicts, or silently stop a graphical session/call. Initial lock/unlock and logout/session switching need the user to be available.

Do not mix a distro Hyprland binary with the bundled plugin/config. Match the GPU wrapper to the actual driver. Preserve installer errors and inspect logs; do not skip failed steps and declare success. Read `docs/DISCORD.md` before adapting voice integration. Never copy credentials, Discord tokens or private user profiles into this repository.

The shell is edited in `shell/src`; `docs/ARCHITECTURE.md` maps the repository, `GLOSSARY.md` defines the names used in it and `docs/adr/` records why it is built this way.

The whole suite runs with `tests/run.py --bundle RESULT --output DIR`, where RESULT is a built `nix build .#arch`. Every test runs in a sandbox and, when it draws, in a private desktop away from the user's session.

Validation available without desktop interaction: `python3 tests/test_arch_installer.py`, `python3 tests/test_binary_cache.py`, `python3 tests/test_system_updates.py`, `python3 tests/test_wallpaper_files.py`, `python3 tests/test_gpu_wrapper.py`, `python3 tests/test_app_store.py`, `python3 tests/test_hotspot.py`, `python3 tests/test_logo_import.py` (needs Pillow), `node tests/test_logo_catalog.cjs`, router tests in `tests/nix-cli`, Python/shell syntax checks, and `nix build .#arch`. A successful build/temp-home test does not establish that PAM, graphics, portals and Discord work on a different Arch machine. State what was tested and keep the target-machine checklist explicit.

GUI validation must use a private headless compositor or offscreen renderer.
Never show nested test windows on the user's display, switch their workspaces,
or change their focus for tests. Use a separate HOME, runtime and D-Bus context.
Applying the production shell to the user's session requires their authorization.
