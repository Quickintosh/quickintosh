"""Remove another desktop completely, and only after Quickintosh is installed and registered.

Order: keep-list pinned, removal simulated and checked, login manager switched if it belongs to the
desktop, packages removed, orphans of that removal removed, per-user settings of that desktop removed.
Everything is journaled: uninstalling Quickintosh reinstalls the packages and restores the settings.
"""
import os
import pwd
import re
import shutil
import subprocess
import tarfile
import time
from pathlib import Path

import i18n

# Packages a desktop removal must never take with it.
KEEP = {
    'arch': ['networkmanager', 'polkit', 'gnome-keyring', 'pipewire', 'pipewire-pulse', 'wireplumber', 'bluez', 'bluez-utils',
             'xdg-desktop-portal', 'xdg-desktop-portal-gtk', 'accountsservice', 'dbus', 'upower', 'xdg-user-dirs', 'flatpak',
             'sudo', 'systemd', 'mkinitcpio', 'linux', 'linux-lts', 'linux-zen', 'grub', 'efibootmgr', 'nix', 'python', 'mesa'],
    'fedora': ['NetworkManager', 'NetworkManager-wifi', 'polkit', 'gnome-keyring', 'gnome-keyring-pam', 'pipewire',
               'pipewire-pulseaudio', 'wireplumber', 'bluez', 'xdg-desktop-portal', 'xdg-desktop-portal-gtk', 'accountsservice',
               'dbus-broker', 'upower', 'xdg-user-dirs', 'flatpak', 'sudo', 'systemd', 'kernel', 'kernel-core', 'grub2-common',
               'shim-x64', 'dnf', 'python3', 'mesa-dri-drivers', 'tuned-ppd', 'policycoreutils'],
    'debian': ['network-manager', 'polkitd', 'pkexec', 'gnome-keyring', 'libpam-gnome-keyring', 'pipewire', 'pipewire-pulse',
               'wireplumber', 'bluez', 'xdg-desktop-portal', 'xdg-desktop-portal-gtk', 'accountsservice', 'dbus-user-session',
               'upower', 'xdg-user-dirs', 'flatpak', 'sudo', 'sudo-rs', 'systemd', 'linux-generic', 'linux-generic-hwe-24.04',
               'grub-efi-amd64-signed', 'shim-signed', 'apt', 'python3', 'snapd', 'ubuntu-drivers-common', 'update-manager',
               'mint-meta-core', 'mintupdate', 'mintsystem', 'mint-common', 'mintsources', 'mintreport', 'timeshift',
               'libgl1-mesa-dri'],
}
# Never in a removal, whatever the simulation says.
CRITICAL = re.compile(r'^(linux(-image|-generic|-lts|-zen|-hardened)?.*|kernel(-core)?|systemd|sudo(-rs)?|grub.*|shim.*|'
                      r'systemd-boot.*|mkinitcpio|dracut|initramfs-tools|nix.*|network-?manager|NetworkManager|apt|dnf5?|pacman|'
                      r'glibc|libc6|bash|coreutils|util-linux|base|filesystem|lightdm|greetd|mint-meta-core)$')
# What makes up each desktop. Groups are expanded with the package manager; missing names are ignored.
TARGETS = {
    'arch': {
        'gnome': ['@gnome', '@gnome-extra', 'gdm', 'gnome-shell', 'gnome-session', 'mutter'],
        'kde': ['@plasma', '@kde-applications', 'plasma-meta', 'kde-applications-meta', 'sddm', 'plasma-workspace', 'kwin'],
        'xfce': ['@xfce4', '@xfce4-goodies'],
        'cinnamon': ['cinnamon', 'nemo', 'cinnamon-translations', 'muffin'],
        'mate': ['@mate', '@mate-extra'],
        'budgie': ['budgie-desktop', 'budgie-extras'],
        'lxqt': ['@lxqt'],
        'sway': ['sway', 'swaybg', 'swayidle', 'swaylock'],
        'cosmic': ['@cosmic', 'cosmic-session', 'cosmic-greeter'],
    },
    'fedora': {
        'gnome': ['gnome-shell', 'gdm', 'gnome-session', 'gnome-session-wayland-session', 'mutter', 'gnome-control-center',
                  'gnome-settings-daemon', 'nautilus', 'gnome-software', 'gnome-initial-setup', 'gnome-classic-session'],
        'kde': ['plasma-workspace', 'plasma-desktop', 'kwin', 'sddm', 'sddm-kcm', 'plasma-login-manager', 'kcm-plasmalogin',
                'plasma-systemsettings', 'dolphin', 'plasma-discover'],
        'xfce': ['xfce4-session', 'xfwm4', 'xfce4-panel', 'xfdesktop', 'thunar', 'xfce4-settings'],
        'cinnamon': ['cinnamon', 'nemo', 'muffin', 'cinnamon-session'],
        'mate': ['mate-session-manager', 'mate-panel', 'marco', 'caja'],
    },
    'debian': {
        'gnome': ['ubuntu-desktop', 'ubuntu-desktop-minimal', 'ubuntu-session', 'gnome-shell', 'gdm3', 'gnome-session',
                  'yaru-theme-gnome-shell', 'gnome-shell-extension-ubuntu-dock', 'gnome-shell-extension-appindicator',
                  'gnome-shell-extension-desktop-icons-ng', 'gnome-shell-extension-ubuntu-tiling-assistant', 'mutter',
                  'gnome-control-center', 'gnome-settings-daemon', 'nautilus', 'task-gnome-desktop'],
        'kde': ['kubuntu-desktop', 'plasma-desktop', 'plasma-workspace', 'kwin-wayland', 'kwin-x11', 'sddm', 'task-kde-desktop'],
        'cinnamon': ['mint-meta-cinnamon', 'cinnamon', 'cinnamon-core', 'cinnamon-session', 'cinnamon-settings-daemon',
                     'cinnamon-control-center', 'nemo', 'muffin', 'task-cinnamon-desktop'],
        'xfce': ['xubuntu-desktop', 'mint-meta-xfce', 'xfce4', 'xfce4-session', 'xfwm4', 'xfce4-panel', 'task-xfce-desktop'],
        'mate': ['ubuntu-mate-desktop', 'mint-meta-mate', 'mate-desktop-environment-core', 'mate-session-manager', 'task-mate-desktop'],
    },
}
# Login managers that belong to a desktop: removing the desktop removes them.
OWNED_MANAGER = i18n.OWNED_MANAGER
GREETER = {'arch': ['lightdm', 'lightdm-gtk-greeter'], 'fedora': ['lightdm', 'lightdm-gtk-greeter'],
           'debian': ['lightdm', 'lightdm-gtk-greeter']}
# Per-user settings of each desktop. Shared files (dconf database, kdeglobals, mimeapps) are never deleted.
USER_PATHS = {
    'gnome': ['.local/share/gnome-shell', '.config/gnome-session', '.local/share/gnome-settings-daemon', '.config/monitors.xml',
              '.cache/gnome-software', '.local/share/gnome-background-properties', '.config/gnome-initial-setup-done',
              '.config/nautilus', '.local/share/nautilus'],
    'kde': ['.config/plasma-org.kde.plasma.desktop-appletsrc', '.config/plasmarc', '.config/plasmashellrc', '.config/kwinrc',
            '.config/kwinrulesrc', '.config/kwinoutputconfig.json', '.config/kglobalshortcutsrc', '.config/ksmserverrc',
            '.config/kscreenlockerrc', '.config/kded5rc', '.config/kded6rc', '.config/powerdevilrc', '.config/krunnerrc',
            '.config/baloofilerc', '.config/kactivitymanagerdrc', '.local/share/plasma', '.local/share/kscreen',
            '.local/share/baloo', '.local/share/kactivitymanagerd', '.config/dolphinrc', '.local/share/dolphin'],
    'cinnamon': ['.cinnamon', '.config/cinnamon', '.config/cinnamon-session', '.local/share/cinnamon', '.config/nemo',
                 '.local/share/nemo'],
    'xfce': ['.config/xfce4', '.config/Thunar', '.local/share/xfce4'],
    'mate': ['.config/mate', '.config/caja'],
    'sway': ['.config/sway'],
    'budgie': ['.config/budgie-desktop', '.config/budgie-extras'],
}
CACHE_GLOBS = {'kde': ['.cache/plasma*', '.cache/ksycoca*'], 'xfce': ['.cache/sessions/xfce4-session-*']}
DCONF = {'gnome': ['/org/gnome/shell/', '/org/gnome/mutter/', '/org/gnome/settings-daemon/', '/org/gnome/nautilus/'],
         'cinnamon': ['/org/cinnamon/', '/org/nemo/'], 'mate': ['/org/mate/']}


def dnf_names(text):
    """Package names from a dnf5 transaction table ("name arch epoch:version repo size"; sizes may be plain bytes)."""
    rows = re.findall(r'(?m)^ (\S+)\s+(?:x86_64|noarch|i686|aarch64)\s+\S+\s+\S+\s+[\d.]+\s+[KMGT]?i?B\s*$', text)
    return list(dict.fromkeys(rows))


class RemovalRefused(RuntimeError):
    pass


class Remover:
    def __init__(self, system):
        self.s = system
        self.family = system.family
        self.pkg = system.packages
        self.run = system.run
        self.log = system.log

    def out(self, args):
        return self.run(args, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True).stdout

    def expand(self, names):
        installed = self.pkg.installed()
        found = []
        for name in names:
            if name.startswith('@'):
                members = self.out(['pacman', '-Sgq', name[1:]]).split() if self.family == 'arch' else []
                found += [m for m in members if m in installed]
            elif name in installed:
                found.append(name)
        return list(dict.fromkeys(found))

    def simulate(self, targets):
        """Every package the removal would take, dependencies included."""
        if self.family == 'arch':
            result = self.run(['pacman', '-Rns', '--print', '--print-format', '%n', *targets], stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, text=True)
            if result.returncode:
                raise RemovalRefused(result.stderr.strip()[-400:])
            return result.stdout.split()
        if self.family == 'fedora':
            result = self.run(['dnf', 'remove', '--assumeno', *targets], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              text=True, env=dict(os.environ, LC_ALL='C'))
            return dnf_names(result.stdout)
        result = self.run(['apt-get', '-s', 'purge', '--auto-remove', *targets], stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, text=True, env=dict(os.environ, LC_ALL='C'))
        # apt keeps a dependency satisfied by installing another provider of it; the receipt would not know it.
        installs = re.findall(r'(?m)^Inst (\S+)', result.stdout)
        if installs:
            raise RemovalRefused(f'removing it would install {", ".join(installs[:12])}')
        return re.findall(r'(?m)^Purg (\S+)', result.stdout)

    def pin(self, names):
        names = [n for n in names if n in self.pkg.installed()]
        if not names:
            return
        command = {'arch': ['pacman', '-D', '--asexplicit'], 'fedora': ['dnf', 'mark', 'user'],
                   'debian': ['apt-mark', 'manual']}[self.family]
        self.run(command+names, check=True, stdout=self.log, stderr=self.log)

    def keep_list(self):
        ours = [n for e in self.s.receipt.data['entries'] if e['kind'] == 'packages' for n in e.get('added', [])]
        return set(KEEP[self.family]) | set(ours)

    def plan(self, desktop):
        targets = self.expand(TARGETS.get(self.family, {}).get(desktop, []))
        if not targets:
            return [], []
        keep = self.keep_list()
        self.pin(sorted(keep))
        removal = self.simulate(targets)
        blocked = sorted(n for n in removal if CRITICAL.match(n) or n in keep)
        if blocked:
            raise RemovalRefused(f'{desktop}: removal would take {", ".join(blocked[:12])}')
        return targets, removal

    def switch_manager(self, desktops):
        """The login manager goes with its desktop: install LightDM first and make it the login manager."""
        manager = self.s.host['display_manager']
        if not any(manager in OWNED_MANAGER.get(d, ()) for d in desktops):
            return
        self.s.recorded_install(GREETER[self.family], upgrade=False)
        self.s.receipt.record(kind='display-manager', was=manager, now='lightdm')
        self.run(['systemctl', 'disable', manager+'.service'], check=False, stdout=self.log, stderr=self.log)
        if self.family == 'debian':
            self.s.receipt.write_file('/etc/X11/default-display-manager', '/usr/sbin/lightdm\n')
        self.run(['systemctl', 'enable', '--force', 'lightdm.service'], check=True, stdout=self.log, stderr=self.log)
        self.s.host['display_manager'] = 'lightdm'
        self.s.default_session()  # LightDM reads the session from AccountsService

    def remove_packages(self, desktop, targets, removal):
        orphans_before = self.orphans()
        self.s.receipt.record(kind='removed-packages', desktop=desktop, names=removal)
        command = {'arch': ['pacman', '-Rns', '--noconfirm', *targets], 'fedora': ['dnf', 'remove', '-y', *targets],
                   'debian': ['apt-get', 'purge', '-y', '--auto-remove', *targets]}[self.family]
        self.run(command, check=True, stdin=subprocess.DEVNULL, stdout=self.log, stderr=self.log,
                     env=dict(os.environ, DEBIAN_FRONTEND='noninteractive'))
        # Only what this removal left orphaned, never orphans the person already had.
        for _ in range(5):
            new = sorted(self.orphans() - orphans_before - self.keep_list())
            if not new:
                break
            self.s.receipt.record(kind='removed-packages', desktop=desktop, names=new)
            command = {'arch': ['pacman', '-Rns', '--noconfirm', *new], 'fedora': ['dnf', 'remove', '-y', *new],
                       'debian': ['apt-get', 'purge', '-y', *new]}[self.family]
            self.run(command, check=True, stdin=subprocess.DEVNULL, stdout=self.log, stderr=self.log,
                     env=dict(os.environ, DEBIAN_FRONTEND='noninteractive'))

    def orphans(self):
        if self.family == 'arch':
            return set(self.out(['pacman', '-Qdtq']).split())
        if self.family == 'fedora':
            return set(dnf_names(self.out(['dnf', 'autoremove', '--assumeno'])))
        return set(re.findall(r'(?m)^Remv (\S+)', self.out(['apt-get', '-s', 'autoremove'])))

    def users(self):
        """Human accounts, read from the system root (tests use a fake one)."""
        root = self.s.root
        entries = pwd.getpwall() if root == Path('/') else [
            pwd.struct_passwd(line.split(':')[:7]) for line in (root/'etc/passwd').read_text().splitlines() if line.count(':') == 6]
        for entry in entries:
            uid = int(entry.pw_uid)
            if 1000 <= uid < 60000 and (root/entry.pw_dir.lstrip('/')).is_dir() and not entry.pw_shell.endswith(('nologin', 'false')):
                yield entry

    def user_settings(self, desktop):
        for user in self.users():
            home = self.s.root/user.pw_dir.lstrip('/')
            paths = [home/p for p in USER_PATHS.get(desktop, [])]
            for pattern in CACHE_GLOBS.get(desktop, []):
                paths += list(home.glob(pattern))
            present = [p for p in paths if p.exists() or p.is_symlink()]
            if present:
                self.s.receipt.backup_trees(present, f'{desktop}-{user.pw_name}')
            for key in DCONF.get(desktop, []):
                dump = self.as_user(user, ['dconf', 'dump', key])
                if dump.strip():
                    self.s.receipt.record(kind='dconf', user=user.pw_name, key=key, dump=dump)
                    self.as_user(user, ['dconf', 'reset', '-f', key])

    def as_user(self, user, command, stdin=None):
        if self.s.root != Path('/') or not shutil.which('dconf') or not shutil.which('dbus-run-session'):
            return ''
        return self.run(['runuser', '-u', user.pw_name, '--', 'dbus-run-session', '--', *command], input=stdin,
                        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True).stdout


def remove(system):
    plan = system.plan
    wanted = [d for d in plan.get('remove', []) if d in system.host.get('desktops', {})]
    unknown = [d for d in wanted if d not in TARGETS.get(system.family, {})]
    if unknown and unknown != ['omarchy']:
        raise RemovalRefused(', '.join(unknown)+': not removable on this system')
    if plan.get('desktop') != 'replace' or not wanted:
        return []
    if 'omarchy' in wanted:
        raise RemovalRefused('omarchy: needs the two-step removal (boot pieces); not automatic yet')
    remover = Remover(system)
    plans = {d: remover.plan(d) for d in wanted}  # every check passes before anything is removed
    remover.switch_manager(wanted)
    for desktop, (targets, removal) in plans.items():
        if targets:
            remover.remove_packages(desktop, targets, removal)
        remover.user_settings(desktop)
    return wanted


def handlers(system):
    remover = Remover(system)

    def removed_packages(entry, notes):
        names = [n for n in entry['names'] if n not in system.packages.installed()]
        if names:
            system.packages.install(names, upgrade=False, log=system.log)

    def display_manager(entry, notes):
        system.run(['systemctl', 'disable', 'lightdm.service'], check=False, stdout=system.log, stderr=system.log)
        system.run(['systemctl', 'enable', '--force', entry['was']+'.service'], check=False, stdout=system.log, stderr=system.log)

    def dconf(entry, notes):
        user = pwd.getpwnam(entry['user'])
        remover.as_user(user, ['dconf', 'load', entry['key']], stdin=entry['dump'])

    return {'removed-packages': removed_packages, 'display-manager': display_manager, 'dconf': dconf}
