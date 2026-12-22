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
               # sound and printing every Ubuntu desktop pulls in: they serve Quickintosh too
               'alsa-base', 'linux-sound-base', 'alsa-utils', 'cups', 'cups-browsed', 'system-config-printer-common',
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
# Made in root's home by LightDM's X server (Mesa's shader cache); the parent folder goes only when empty.
ROOT_CACHES = ('/root/.cache', '/root/.cache/mesa_shader_cache', '/root/.cache/mesa_shader_cache_db')
# What a desktop pulls in that serves any desktop: hardware, sound, printing, networking, input methods, fonts,
# accessibility, logins. A removal keeps these (pinned and recorded like the keep-list). Names from Arch, Fedora and
# Ubuntu; Ubuntu's whole desktop hangs on ubuntu-desktop-minimal, so there they would all go with it.
SUPPORT = re.compile(
    r'^(fonts-.*|.*-fonts(-.*)?|noto-.*|ttf-.*|'
    r'cups.*|.*-cups|printer-driver-.*|foomatic.*|gutenprint.*|hplip.*|sane.*|ipp-usb|system-config-printer.*|'
    r'pipewire.*|wireplumber|alsa-.*|pulseaudio.*|sof-firmware|'
    r'(network-manager|NetworkManager|networkmanager)-(openvpn|pptp|vpnc|openconnect|l2tp|fortisslvpn|strongswan|sstp|'
    r'wifi|bluetooth|wwan|adsl|team|ppp)|openvpn|wpa_?supplicant|modemmanager|ModemManager|mobile-broadband-provider-info|'
    r'ibus.*|fcitx.*|im-config|'
    r'power-profiles-daemon|tuned(-ppd)?|switcheroo-control|iio-sensor-proxy|systemd-oomd(-defaults)?|bolt|fwupd.*|'
    r'thermald|rfkill|upower|udisks2|gvfs.*|'
    r'fprintd.*|libpam-(fprintd|sss|pwquality|gnome-keyring)|sssd.*|realmd|'
    r'orca|speech-dispatcher.*|brltty|espeak.*|'
    r'spice-vdagent|qemu-guest-agent|open-vm-tools.*|virtualbox-guest.*|'
    r'gstreamer1(\.0)?-pipewire|.*-pixbuf-loader|heif-gdk-pixbuf|inputattach|pcmciautils|policykit-desktop-privileges|'
    r'xdg-utils|xdg-user-dirs|zip|unzip|p7zip.*|7zip|memtest86\+|gamemode.*)$')
ACCOUNT_FILES = ('etc/passwd', 'etc/shadow', 'etc/group', 'etc/gshadow')
# Providers apt may install in place of what a removed desktop provided, before the removal is refused instead.
MAX_STAND_INS = 4
# What package managers leave beside a removed or replaced config file.
SAVED_COPIES = ('.pacsave', '.pacnew', '.rpmsave', '.rpmnew', '.dpkg-old', '.dpkg-dist', '.dpkg-new', '.ucf-old', '.ucf-dist')
# Login managers that belong to a desktop: removing the desktop removes them.
OWNED_MANAGER = i18n.OWNED_MANAGER
# The login screen that replaces one removed with its desktop (i18n.REPLACEMENT_MANAGER), with its greeter. SDDM needs
# one greeter display server: its X11 one (the Wayland one brings Weston).
GREETER = {'arch': ['lightdm', 'lightdm-gtk-greeter'], 'fedora': ['sddm', 'sddm-x11'],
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

    def simulate(self, targets, stand_ins=True):
        """Every package the removal would take, dependencies included."""
        if self.family == 'arch':
            # The same set as the -Rns removal below: pacman refuses --nosave beside --print.
            result = self.run(['pacman', '-Rs', '--print', '--print-format', '%n', *targets], stdout=subprocess.PIPE,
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
        # apt keeps a dependency of a package that stays satisfied by installing another provider of it (Software
        # Updater needs a polkit agent and a notification daemon, which GNOME Shell provided). A few of those are
        # installed first as a recorded install, so the uninstall takes them away once the desktop is back; more,
        # or ones that do not settle it, mean the removal would reshape the system: refused.
        installs = re.findall(r'(?m)^Inst (\S+)', result.stdout)
        if installs and stand_ins and len(installs) <= MAX_STAND_INS:
            self.s.recorded_install(installs, upgrade=False)
            return self.simulate(targets, stand_ins=False)
        if installs:
            raise RemovalRefused(f'removing it would install {", ".join(installs[:12])}')
        return re.findall(r'(?m)^Purg (\S+)', result.stdout)

    def pin(self, names):
        """Mark the keep-list as installed by the person, so no removal takes it as an orphan; undone after."""
        reasons = self.pkg.reasons()
        # Only what a removal could take as an orphan: group members are not (dnf removes them with their group).
        pinned = {n: reasons[n] for n in sorted(set(names) & set(reasons)) if reasons[n] in ('dependency', 'auto', 'weak')}
        if not pinned:
            return
        self.s.receipt.record(kind='install-reason', reasons=pinned)
        self.pkg.mark_kept(pinned, log=self.log)

    def keep_list(self):
        ours = [n for e in self.s.receipt.data['entries'] if e['kind'] == 'packages' for n in e.get('added', [])]
        return set(KEEP[self.family]) | set(ours)

    def keeps_its_manager(self):
        """The login screen is already the one that would replace it: it stays, with its greeter."""
        return self.s.host['display_manager'] == i18n.REPLACEMENT_MANAGER[self.family]

    def plan(self, desktop):
        targets = self.expand(TARGETS.get(self.family, {}).get(desktop, []))
        if self.keeps_its_manager():
            targets = [t for t in targets if t not in GREETER[self.family]]
        if not targets:
            return [], []
        if self.keeps_its_manager() and not set(GREETER[self.family]) <= self.pkg.installed():
            # Its greeter may come from the desktop (SDDM's Plasma one, which needs KWin): its own comes first, so
            # the simulation below does not take the login screen with the desktop. Recorded: the uninstall removes it.
            self.s.recorded_install(GREETER[self.family], upgrade=False)
        keep = self.keep_list() | (set(GREETER[self.family]) if self.keeps_its_manager() else set())
        self.pin(sorted(keep))
        removal = self.simulate(targets)
        support = sorted(n for n in removal if SUPPORT.match(n) and n not in targets and n not in keep)
        if support:
            self.pin(support)
            keep |= set(support)
            removal = self.simulate(targets)
        print(f'{desktop}: {len(removal)} packages would go: {" ".join(sorted(removal))}', file=self.log, flush=True)
        blocked = sorted(n for n in removal if CRITICAL.match(n) or n in keep)
        if blocked:
            raise RemovalRefused(f'{desktop}: removal would take {", ".join(blocked[:12])}')
        return targets, removal

    def switch_manager(self, desktops):
        """The login manager goes with its desktop: install another first and make it the login manager."""
        manager = self.s.host['display_manager']
        replacement = i18n.REPLACEMENT_MANAGER[self.family]
        if not any(manager in OWNED_MANAGER.get(d, ()) for d in desktops):
            return False
        if self.keeps_its_manager():
            return False  # it stays (plan() added its own greeter)
        # LightDM runs its X server as root: its shader cache lands in root's home (GDM's Wayland greeter never did).
        root = self.s.root
        missing = [p for p in ROOT_CACHES if not os.path.lexists(root/p.lstrip('/'))]
        if missing:
            self.s.receipt.record(kind='created-caches', paths=missing)
        self.s.recorded_install(GREETER[self.family], upgrade=False)
        # Debian's packages link display-manager.service by hand (gdm3.service has no [Install]): the link comes back
        # exactly as it was, since enabling the old manager again does not make it.
        alias = self.s.root/'etc/systemd/system/display-manager.service'
        self.s.receipt.record(kind='display-manager', was=manager, now=replacement,
                              alias=os.readlink(alias) if alias.is_symlink() else None)
        self.run(['systemctl', 'disable', manager+'.service'], check=False, stdout=self.log, stderr=self.log)
        if self.family == 'debian':
            self.s.receipt.write_file('/etc/X11/default-display-manager', f'/usr/sbin/{replacement}\n')
        self.run(['systemctl', 'enable', '--force', replacement+'.service'], check=True, stdout=self.log, stderr=self.log)
        self.link_manager(replacement)
        self.s.host['display_manager'] = replacement
        self.s.default_session()  # the new login screen's session and automatic login
        return True

    def link_manager(self, name):
        """display-manager.service names this login screen. Debian's lightdm.service has no [Install], so enabling it
        links nothing; and a purge of the old one (deb-systemd-helper) deletes the link it once made, whatever it
        points to now. Undone with the display-manager entry, which puts the old link back exactly."""
        root = self.s.root
        unit = next((u for u in (f'usr/lib/systemd/system/{name}.service', f'lib/systemd/system/{name}.service')
                     if (root/u).is_file()), None)
        link = root/'etc/systemd/system/display-manager.service'
        if not unit or (link.is_symlink() and Path(os.readlink(link)).name == f'{name}.service'):
            return
        if link.is_symlink() or link.exists():
            link.unlink()
        link.parent.mkdir(parents=True, exist_ok=True)
        link.symlink_to('/'+unit)
        self.run(['systemctl', 'daemon-reload'], check=False, stdout=self.log, stderr=self.log)

    def save_configs(self, names, label):
        """A copy of the system settings these packages own, put back over the defaults their reinstall brings."""
        root = self.s.root
        paths = sorted({p for p in self.pkg.files(names) if p.startswith('/etc/') and not p.endswith('/')})
        present = [root/p.lstrip('/') for p in paths if (root/p.lstrip('/')).is_symlink() or (root/p.lstrip('/')).is_file()]
        if not present:
            return
        receipt = self.s.receipt
        receipt.backups.mkdir(parents=True, exist_ok=True)
        archive = receipt.backups/f'configs-{label}-{time.time_ns()}.tar.gz'
        with tarfile.open(archive, 'w:gz') as tar:
            for path in present:
                tar.add(path, arcname=str(path.relative_to(root)))
        os.chmod(archive, 0o600)
        kept = [p+suffix for p in paths for suffix in SAVED_COPIES if (root/(p+suffix).lstrip('/')).exists()]
        receipt.record(kind='removed-configs', archive='/'+str(archive.relative_to(root)),
                       paths=['/'+str(p.relative_to(root)) for p in present], kept=kept)

    def remove_packages(self, desktop, targets, removal):
        orphans_before = self.orphans()
        self.save_configs(removal, desktop)  # before the removal entry: undone after the reinstall
        reasons = self.pkg.reasons()
        self.s.receipt.record(kind='removed-packages', desktop=desktop, names=removal, script_folders=self.s.script_folders(),
                              reasons={n: reasons[n] for n in removal if n in reasons})
        command = {'arch': ['pacman', '-Rns', '--noconfirm', *targets], 'fedora': ['dnf', 'remove', '-y', *targets],
                   'debian': ['apt-get', 'purge', '-y', '--auto-remove', *targets]}[self.family]
        self.purge(command)
        # Only what this removal left orphaned, never orphans the person already had.
        for _ in range(5):
            new = sorted(self.orphans() - orphans_before - self.keep_list())
            if not new:
                break
            self.save_configs(new, desktop)
            reasons = self.pkg.reasons()
            self.s.receipt.record(kind='removed-packages', desktop=desktop, names=new, script_folders=self.s.script_folders(),
                                  reasons={n: reasons[n] for n in new if n in reasons})
            command = {'arch': ['pacman', '-Rns', '--noconfirm', *new], 'fedora': ['dnf', 'remove', '-y', *new],
                       'debian': ['apt-get', 'purge', '-y', *new]}[self.family]
            self.purge(command)

    def purge(self, command):
        """Run a removal. System accounts its scripts delete (gdm3: "deluser --system gdm") are kept line by line,
        after the removal entry: the uninstall puts them back before the reinstall, which then keeps their IDs.
        So are install reasons it changes on packages that stay (apt marks what a removed metapackage depended on as
        manually installed)."""
        before = self.account_lines()
        reasons_before = self.pkg.reasons()
        try:
            self.run(command, check=True, stdin=subprocess.DEVNULL, stdout=self.log, stderr=self.log,
                     env=dict(os.environ, DEBIAN_FRONTEND='noninteractive'))
        finally:
            reasons_after = self.pkg.reasons()
            changed = {n: r for n, r in reasons_before.items() if n in reasons_after and reasons_after[n] != r}
            if changed:
                self.s.receipt.record(kind='install-reason', reasons=changed)
            after = self.account_lines()
            system_names = {fields[0] for path in ('etc/passwd', 'etc/group') for fields in map(lambda l: l.split(':'), before[path])
                      if len(fields) > 3 and fields[2].isdigit() and int(fields[2]) < 1000}
            gone = {}
            for path in ACCOUNT_FILES:
                left = {line.split(':', 1)[0] for line in after[path]}
                lines = [[i, line] for i, line in enumerate(before[path])
                         if line.split(':', 1)[0] in system_names and line.split(':', 1)[0] not in left]
                if lines:
                    gone[path] = lines
            if gone:
                self.s.receipt.record(kind='removed-accounts', lines=gone)

    def account_lines(self):
        found = {}
        for path in ACCOUNT_FILES:
            try:
                found[path] = (self.s.root/path).read_text().splitlines(True)
            except OSError:
                found[path] = []
        return found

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
    switched = remover.switch_manager(wanted)
    for desktop, (targets, removal) in plans.items():
        if targets:
            remover.remove_packages(desktop, targets, removal)
        remover.user_settings(desktop)
    if switched:
        remover.link_manager(i18n.REPLACEMENT_MANAGER[system.family])  # the purges may have taken the link
    return wanted


def handlers(system):
    remover = Remover(system)

    def removed_packages(entry, notes):
        names = [n for n in entry['names'] if n not in system.packages.installed()]
        system.restore_owned_folders(entry.get('script_folders'))  # the removal's purge scripts took them
        if names:
            # Exactly what went: the list holds the weak dependencies that went with it, and no new ones come.
            system.packages.install(names, upgrade=False, log=system.log, weak=False)
            # Installing by name marks each one as the person's: each gets back the reason it had.
            system.packages.set_reasons({n: r for n, r in entry.get('reasons', {}).items() if n in names}, log=system.log)

    def removed_accounts(entry, notes):
        for path, lines in entry['lines'].items():
            target = system.root/path
            if not target.is_file():
                continue
            current = target.read_text().splitlines(True)
            for index, line in sorted(lines):  # first to last: each goes back to its own place
                name = line.split(':', 1)[0]
                current = [old for old in current if old.split(':', 1)[0] != name]
                current.insert(min(index, len(current)), line)
            with open(target, 'r+') as handle:  # in place: the file keeps its owner and mode (shadow)
                handle.write(''.join(current))
                handle.truncate()

    def removed_configs(entry, notes):
        root = system.root
        with tarfile.open(system.receipt.at(entry['archive'])) as tar:
            tar.extractall(root, filter='tar', numeric_owner=True)
        for path in entry['paths']:
            for suffix in SAVED_COPIES:
                copy = root/(path+suffix).lstrip('/')
                if path+suffix not in entry['kept'] and (copy.exists() or copy.is_symlink()):
                    copy.unlink()

    def created_caches(entry, notes):
        for path in sorted(entry['paths'], key=len, reverse=True):
            target = system.root/path.lstrip('/')
            if target.is_dir() and not target.is_symlink():
                if path in ROOT_CACHES[1:]:
                    shutil.rmtree(target)
                elif not any(target.iterdir()):
                    target.rmdir()

    def install_reason(entry, notes):
        installed = system.packages.installed()
        system.packages.set_reasons({n: r for n, r in entry['reasons'].items() if n in installed}, log=system.log)

    def display_manager(entry, notes):
        system.run(['systemctl', 'disable', entry.get('now', 'lightdm')+'.service'], check=False, stdout=system.log,
                   stderr=system.log)
        system.run(['systemctl', 'enable', '--force', entry['was']+'.service'], check=False, stdout=system.log, stderr=system.log)
        link = system.root/'etc/systemd/system/display-manager.service'
        if entry.get('alias'):
            if link.is_symlink() or link.exists():
                link.unlink()
            link.parent.mkdir(parents=True, exist_ok=True)
            link.symlink_to(entry['alias'])
            system.run(['systemctl', 'daemon-reload'], check=False, stdout=system.log, stderr=system.log)
        elif 'alias' in entry and link.is_symlink() and Path(os.readlink(link)).name == entry.get('now', 'lightdm')+'.service':
            link.unlink()  # there was none: the one made for the replacement goes

    def dconf(entry, notes):
        user = pwd.getpwnam(entry['user'])
        remover.as_user(user, ['dconf', 'load', entry['key']], stdin=entry['dump'])

    return {'removed-packages': removed_packages, 'removed-configs': removed_configs, 'install-reason': install_reason,
            'removed-accounts': removed_accounts,
            'display-manager': display_manager, 'dconf': dconf, 'created-caches': created_caches}
