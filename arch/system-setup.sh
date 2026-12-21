#!/usr/bin/env bash
# Explicit host setup only. Never run this on the developer's NixOS host.
set -euo pipefail
if [[ $EUID != 0 ]]; then echo 'Use sudo bash arch/system-setup.sh' >&2; exit 1; fi
source /etc/os-release
if [[ " ${ID:-} ${ID_LIKE:-} " != *' arch '* ]]; then echo 'Arch/Arch-derived system required' >&2; exit 1; fi
# Full upgrade: never create a pacman partial upgrade. Keep normal pacman prompts.
pacman -Syu --needed nix python dbus polkit gnome-keyring pipewire pipewire-pulse wireplumber \
  xdg-desktop-portal xdg-desktop-portal-gtk gvfs fuse3 udisks2 fontconfig libnotify accountsservice upower bluez bluez-utils networkmanager dnsmasq iw ddcutil brightnessctl
systemctl enable --now nix-daemon.socket
# Prebuilt Quickintosh bundles: the daemon only substitutes from caches root trusts.
cache_content='extra-substituters = https://quickintosh.cachix.org
extra-trusted-public-keys = quickintosh.cachix.org-1:B04vWXj0jhmDGZ+w3MRFzVxnrEScH+x6uO9GyOlHp6A='
cache_changed=0
if [[ ! -f /etc/nix/quickintosh.conf || $(</etc/nix/quickintosh.conf) != "$cache_content" ]]; then
  printf '%s\n' "$cache_content" | install -Dm644 /dev/stdin /etc/nix/quickintosh.conf
  cache_changed=1
fi
if ! grep -qxF '!include quickintosh.conf' /etc/nix/nix.conf 2>/dev/null; then
  if [[ -s /etc/nix/nix.conf && -n $(tail -c 1 /etc/nix/nix.conf) ]]; then echo >>/etc/nix/nix.conf; fi
  printf '%s\n' '!include quickintosh.conf' >>/etc/nix/nix.conf
  cache_changed=1
fi
if (( cache_changed )); then systemctl try-restart nix-daemon.service; fi
python3 "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/pam_setup.py"
printf '%s\n' 'Host prerequisites installed. Run arch/install.sh doctor and install as your regular user.' \
  'Existing display manager, network configuration and GPU driver were not replaced.' \
  'If Nix denies access, follow the ArchWiki Nix build-users/daemon setup and open a new login shell.'
