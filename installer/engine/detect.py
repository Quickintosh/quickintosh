"""Read-only facts about the host. Every path is taken relative to `root`, so tests use fake systems."""
import json
import os
import re
import shutil
from pathlib import Path

FAMILIES = {'arch': 'arch', 'fedora': 'fedora', 'debian': 'debian', 'ubuntu': 'debian'}
# Session file stem -> desktop id. Several stems can belong to one desktop.
DESKTOPS = {
    'gnome': 'gnome', 'gnome-wayland': 'gnome', 'gnome-xorg': 'gnome', 'ubuntu': 'gnome', 'ubuntu-wayland': 'gnome',
    'ubuntu-xorg': 'gnome', 'gnome-classic': 'gnome', 'gnome-classic-xorg': 'gnome',
    'plasma': 'kde', 'plasmawayland': 'kde', 'plasmax11': 'kde',
    'cinnamon': 'cinnamon', 'cinnamon-wayland': 'cinnamon', 'cinnamon2d': 'cinnamon',
    'xfce': 'xfce', 'xfce-wayland': 'xfce', 'mate': 'mate', 'budgie-desktop': 'budgie', 'lxqt': 'lxqt',
    'cosmic': 'cosmic', 'sway': 'sway', 'hyprland': 'hyprland', 'hyprland-uwsm': 'hyprland', 'niri': 'niri',
    'omarchy': 'omarchy',
}
MANAGERS = ('gdm', 'gdm3', 'sddm', 'plasmalogin', 'lightdm', 'greetd', 'lxdm', 'cosmic-greeter', 'ly')


def os_release(root=Path('/')):
    for name in ('etc/os-release', 'usr/lib/os-release'):
        path = root/name
        if path.is_file():
            data = {}
            for line in path.read_text(errors='replace').splitlines():
                key, sep, value = line.partition('=')
                if sep and re.fullmatch(r'[A-Z_]+', key):
                    data[key] = value.strip().strip('"\'')
            return data
    return {}


def family(release):
    """arch, fedora or debian; None when unsupported. Omarchy (ID=omarchy) and Mint (ID=linuxmint) go by ID_LIKE."""
    ids = [release.get('ID', '')] + release.get('ID_LIKE', '').split()
    if release.get('ID') == 'nixos':
        return 'nixos'
    for value in ids:
        if value in FAMILIES:
            return FAMILIES[value]
    return None


def desktops(root=Path('/')):
    """Installed desktops from their session files, with the files that prove each one."""
    found = {}
    for directory in ('usr/share/wayland-sessions', 'usr/share/xsessions', 'usr/local/share/wayland-sessions'):
        for entry in sorted((root/directory).glob('*.desktop')):
            stem = entry.stem.lower()
            if stem.startswith('quickintosh'):
                continue
            desktop = DESKTOPS.get(stem)
            if desktop is None:
                text = entry.read_text(errors='replace')
                names = re.search(r'(?m)^DesktopNames=(.*)$', text)
                desktop = (names.group(1).split(';')[0].lower() if names else stem) or stem
            found.setdefault(desktop, []).append('/'+str(entry.relative_to(root)))
    if omarchy(root):
        found.setdefault('omarchy', []).append('/usr/share/omarchy' if (root/'usr/share/omarchy').exists() else '/etc/os-release')
    return found


def omarchy(root=Path('/')):
    release = os_release(root)
    return release.get('ID') == 'omarchy' or (root/'usr/share/omarchy').is_dir() or (root/'usr/bin/omarchy').exists()


def unit_present(link, root):
    """An enabled unit whose file still exists, resolved inside root (absolute links point into it)."""
    if link.is_symlink():
        target = Path(os.readlink(link))
        return (root/target.relative_to('/') if target.is_absolute() else link.parent/target).exists()
    return link.exists()


def display_manager(root=Path('/')):
    """The enabled login manager service name (without .service), 'none' for a text login."""
    link = root/'etc/systemd/system/display-manager.service'
    if link.is_symlink():
        name = Path(os.readlink(link)).name.removesuffix('.service')
        return name
    wants = root/'etc/systemd/system/multi-user.target.wants'
    for manager in MANAGERS:
        if unit_present(wants/f'{manager}.service', root):
            return manager
    for unit in (root/'etc/systemd/system').glob('getty.target.wants/ly@*.service'):
        return 'ly'
    if list((root/'etc/systemd/system').glob('*.wants/ly@*.service')):
        return 'ly'
    return 'none'


def gpus(root=Path('/')):
    vendors = {'0x10de': 'nvidia', '0x1002': 'amd', '0x8086': 'intel', '0x1af4': 'virtio', '0x15ad': 'vmware', '0x1234': 'qemu'}
    found = []
    for card in sorted((root/'sys/class/drm').glob('card[0-9]')):
        vendor = card/'device/vendor'
        if vendor.is_file():
            found.append(vendors.get(vendor.read_text().strip(), vendor.read_text().strip()))
    return found


def nix(root=Path('/')):
    """How Nix is present, so we reuse it and never remove someone else's install."""
    if (root/'etc/NIXOS').exists():
        return {'kind': 'nixos'}
    if (root/'nix/receipt.json').is_file():
        try:
            receipt = json.loads((root/'nix/receipt.json').read_text())
        except ValueError:
            receipt = {}
        determinate = (root/'usr/local/bin/determinate-nixd').exists() or 'determinate' in json.dumps(receipt).lower()
        return {'kind': 'determinate' if determinate else 'nix-installer', 'version': receipt.get('version')}
    for package in ('var/lib/pacman/local', ):
        if any((root/package).glob('nix-[0-9]*')):
            return {'kind': 'package'}
    if (root/'usr/lib/systemd/system/nix-daemon.socket').exists() and (root/'usr/bin/nix').exists():
        return {'kind': 'package'}
    if (root/'nix/var/nix/profiles/default/bin/nix').exists():
        return {'kind': 'scripted'}
    if (root/'nix/store').is_dir():
        return {'kind': 'unknown'}
    return {'kind': 'none'}


def free_gib(path):
    while not path.exists():
        path = path.parent
    return shutil.disk_usage(path).free // 2**30


def removable(release, found):
    """Desktops the engine knows how to remove on this family (Omarchy needs its own two-step removal)."""
    import desktops as removal
    return sorted(d for d in found if d in removal.TARGETS.get(family(release), {}))


def host(root=Path('/')):
    release = os_release(root)
    found = desktops(root)
    return {
        'id': release.get('ID', ''), 'name': release.get('PRETTY_NAME') or release.get('NAME', ''),
        'version': release.get('VERSION_ID', ''), 'family': family(release),
        'desktops': found, 'removable': removable(release, found), 'omarchy': omarchy(root),
        'display_manager': display_manager(root),
        'gpus': gpus(root), 'nix': nix(root),
        'ostree': (root/'run/ostree-booted').exists(),
        'selinux': (root/'sys/fs/selinux/enforce').is_file() and (root/'sys/fs/selinux/enforce').read_text().strip() == '1',
        'userns_restricted': (root/'proc/sys/kernel/apparmor_restrict_unprivileged_userns').is_file() and
                             (root/'proc/sys/kernel/apparmor_restrict_unprivileged_userns').read_text().strip() == '1',
        'free_gib': free_gib(root/'nix'),
    }


if __name__ == '__main__':
    print(json.dumps(host(), indent=2))
