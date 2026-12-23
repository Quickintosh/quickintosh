# Nix builds the desktop for every distribution

The shell depends on a patched Hyprland, plugins built against that exact binary, and patched Qt and GTK programs. Distribution packages move on their own schedule and would break that match, so Arch, Fedora, Ubuntu and Mint all receive the same pinned Nix bundle from a binary cache, and only drivers, login and system services come from the distribution. The price is disk space and a second package store; memory and speed at run time are those of ordinary programs.

## Considered Options

Native packages per distribution: each would need its own patched compositor and its own tests for every update of Hyprland or Qt.
