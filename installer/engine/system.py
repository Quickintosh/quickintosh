"""Privileged host changes for Arch, Fedora and Debian-family systems. Every change goes through the Receipt."""
import json
import gzip
import os
import pwd
import re
import shutil
import subprocess
import time
from pathlib import Path

from receipt import Receipt

# Host pieces only: PAM, system D-Bus services, udev/logind and kernel interfaces. Everything else is in the Nix bundle.
PACKAGES = {
    'python':      {'arch': 'python', 'fedora': 'python3', 'debian': 'python3'},
    'git':         {'arch': 'git', 'fedora': 'git', 'debian': 'git'},
    'updates':     {'arch': 'pacman-contrib'},
    'dbus-user':   {'debian': 'dbus-user-session'},
    'polkit':      {'arch': 'polkit', 'fedora': 'polkit', 'debian': ['polkitd', 'pkexec']},
    'keyring':     {'arch': 'gnome-keyring', 'fedora': ['gnome-keyring', 'gnome-keyring-pam'], 'debian': ['gnome-keyring', 'libpam-gnome-keyring']},
    'pipewire':    {'arch': ['pipewire', 'pipewire-pulse', 'wireplumber'], 'fedora': ['pipewire', 'pipewire-pulseaudio', 'wireplumber'],
                    'debian': ['pipewire', 'pipewire-pulse', 'wireplumber']},
    'portal':      {'arch': ['xdg-desktop-portal', 'xdg-desktop-portal-gtk'], 'fedora': ['xdg-desktop-portal', 'xdg-desktop-portal-gtk'],
                    'debian': ['xdg-desktop-portal', 'xdg-desktop-portal-gtk']},
    'storage':     {'arch': ['gvfs', 'gvfs-smb', 'gvfs-mtp', 'fuse3', 'udisks2'], 'fedora': ['gvfs', 'gvfs-smb', 'gvfs-mtp', 'fuse3', 'udisks2'],
                    'debian': ['gvfs', 'gvfs-backends', 'fuse3', 'udisks2']},
    'desktop-base': {'arch': ['fontconfig', 'libnotify', 'accountsservice', 'upower', 'networkmanager', 'xorg-xwayland',
                              'gsettings-desktop-schemas', 'dconf', 'xdg-user-dirs', 'pavucontrol'],
                     'fedora': ['fontconfig', 'libnotify', 'accountsservice', 'upower', 'NetworkManager', 'xorg-x11-server-Xwayland',
                                'gsettings-desktop-schemas', 'dconf', 'xdg-user-dirs', 'pavucontrol'],
                     # Xwayland loads EGL at run time and aborts without it; no Debian dependency says so.
                     'debian': ['fontconfig', 'libnotify-bin', 'accountsservice', 'upower', 'network-manager', 'xwayland',
                                'libegl1', 'libegl-mesa0', 'libgl1-mesa-dri',
                                'gsettings-desktop-schemas', 'dconf-service', 'xdg-user-dirs', 'pavucontrol']},
    'displays':    {'arch': ['ddcutil', 'brightnessctl'], 'fedora': ['ddcutil', 'brightnessctl'], 'debian': ['ddcutil', 'brightnessctl']},
    'bluetooth':   {'arch': ['bluez', 'bluez-utils'], 'fedora': 'bluez', 'debian': 'bluez'},
    'flatpak':     {'arch': 'flatpak', 'fedora': 'flatpak', 'debian': 'flatpak'},
    'kdeconnect':  {'arch': 'kdeconnect', 'fedora': 'kde-connect', 'debian': 'kdeconnect'},
    'selinux':     {'fedora': 'policycoreutils-python-utils'},
}
# Flatpak is core: the App Store installs every app through it (Spotify too).
CORE = ['python', 'git', 'updates', 'dbus-user', 'polkit', 'keyring', 'pipewire', 'portal', 'storage', 'desktop-base', 'displays',
        'flatpak']
# Wizard choices that need host packages.
OPTIONAL = {'bluetooth': ['bluetooth'], 'kdeconnect': ['kdeconnect']}


def package_names(family, groups):
    names = []
    for group in groups:
        value = PACKAGES[group].get(family, [])
        for name in [value] if isinstance(value, str) else value:
            if name not in names:
                names.append(name)
    return names


def wanted_groups(plan, host):
    groups = list(CORE)
    for option, extra in OPTIONAL.items():
        if plan.get('apps', {}).get(option, option != 'kdeconnect'):
            groups += extra
    if host.get('family') == 'fedora' and host.get('selinux'):
        groups.append('selinux')
    return groups


class Packages:
    """The host package manager, with the few queries the journal needs. Non-interactive: the wizard already asked."""
    def __init__(self, family, run=subprocess.run, root=Path('/')):
        self.family = family
        self.run = run
        self.root = Path(root)

    def out(self, args):
        return self.run(args, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, check=False).stdout

    def installed(self):
        if self.family == 'arch':
            return set(self.out(['pacman', '-Qq']).split())
        if self.family == 'fedora':
            return set(self.out(['rpm', '-qa', '--qf', '%{NAME}\n']).split())
        return {line.split('\t')[0] for line in self.out(['dpkg-query', '-W', '-f', '${Package}\t${Status}\n']).splitlines()
                if line.endswith('install ok installed')}

    def explicit(self):
        """Packages installed by the person, not pulled in as dependencies."""
        return {name for name, reason in self.reasons().items() if reason in ('explicit', 'manual', 'user')}

    def reasons(self):
        """Why each package is installed, in the package manager's own terms: explicit or dependency (pacman), manual
        or auto (apt), user, dependency, weak or group:ID (dnf; plain group when no group lists it)."""
        if self.family == 'arch':
            found = dict.fromkeys(self.out(['pacman', '-Qdq']).split(), 'dependency')
            found.update(dict.fromkeys(self.out(['pacman', '-Qeq']).split(), 'explicit'))
            return found
        if self.family == 'fedora':
            words = {'User': 'user', 'External User': 'user', 'Dependency': 'dependency', 'Weak Dependency': 'weak',
                     'Group': 'group', 'Clean': 'dependency'}
            found = {}
            groups = self.dnf_groups()
            for line in self.out(['dnf', 'repoquery', '--installed', '--queryformat', '%{name}\t%{reason}\n']).splitlines():
                name, _, reason = line.partition('\t')
                if reason in words:
                    found[name] = words[reason]
                    if reason == 'Group' and name in groups:
                        found[name] = 'group:'+groups[name]
            return found
        found = dict.fromkeys(self.out(['apt-mark', 'showauto']).split(), 'auto')
        found.update(dict.fromkeys(self.out(['apt-mark', 'showmanual']).split(), 'manual'))
        return found

    def dnf_groups(self):
        """Package to the installed group that lists it, from dnf5's own record (a removal leaves it listed)."""
        path = self.root/'usr/lib/sysimage/libdnf5/groups.toml'
        try:
            import tomllib
            with open(path, 'rb') as f:
                groups = tomllib.load(f).get('groups', {})
        except (ImportError, OSError, ValueError):
            return {}
        found = {}
        for group in sorted(groups):
            for name in groups[group].get('packages', []):
                found.setdefault(name, group)
        return found

    MARK = {'arch': {'explicit': ['pacman', '-D', '--asexplicit'], 'dependency': ['pacman', '-D', '--asdeps']},
            'debian': {'manual': ['apt-mark', 'manual'], 'auto': ['apt-mark', 'auto']},
            # dnf asks before changing a reason. A group reason needs its group: those keep the reason dnf gives them.
            'fedora': {'user': ['dnf', 'mark', '-y', 'user'], 'dependency': ['dnf', 'mark', '-y', 'dependency'],
                       'weak': ['dnf', 'mark', '-y', 'weak']}}
    KEPT_REASON = {'arch': 'explicit', 'debian': 'manual', 'fedora': 'user'}

    def set_reasons(self, reasons, log=None):
        """Mark packages with the reasons given ({name: reason}), as reasons() reports them."""
        by_reason = {}
        for name, reason in reasons.items():
            by_reason.setdefault(reason, []).append(name)
        for reason, names in sorted(by_reason.items()):
            command = self.MARK[self.family].get(reason)
            if self.family == 'fedora' and reason.startswith('group:'):
                command = ['dnf', 'mark', '-y', 'group', reason.split(':', 1)[1]]
            if command:
                self.run(command+sorted(names), check=True, stdin=subprocess.DEVNULL, stdout=log, stderr=log)

    def mark_kept(self, names, log=None):
        """Mark packages as the person's, so no removal takes them as orphans."""
        self.set_reasons(dict.fromkeys(names, self.KEPT_REASON[self.family]), log)

    def install(self, names, upgrade=True, log=None, weak=True):
        """weak=False: these names and their hard dependencies only (dnf's weak ones are left out; apt never takes
        recommends here, pacman has none)."""
        env = dict(os.environ, DEBIAN_FRONTEND='noninteractive')
        if self.family == 'arch':
            # Arch never supports partial upgrades: installing means a full upgrade.
            command = ['pacman', '-Syu' if upgrade else '-S', '--needed', '--noconfirm', *names]
        elif self.family == 'fedora':
            # A dead third-party repository must not stop the install; the packages come from the distribution.
            command = ['dnf', 'install', '-y', '--setopt=skip_if_unavailable=True',
                       *([] if weak else ['--setopt=install_weak_deps=False']), *names]
        else:
            # apt-get update fails for one dead repository (an old PPA) though the others are fresh: the install
            # below fails by itself when a package really cannot be found.
            self.run(['apt-get', 'update'], check=False, env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=log)
            command = ['apt-get', 'install', '-y', '--no-install-recommends', *names]
        # No terminal input: nothing can answer a prompt here, and apt takes over any terminal it is given.
        self.run(command, check=True, env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=log)

    def files(self, names):
        if not names:
            return []
        if self.family == 'arch':
            return self.out(['pacman', '-Qlq', *names]).splitlines()
        if self.family == 'fedora':
            return self.out(['rpm', '-ql', *names]).splitlines()
        return [line for name in names for line in self.out(['dpkg', '-L', name]).splitlines()]

    def owned_all(self):
        """Every path an installed package owns."""
        if self.family == 'arch':
            lines = self.out(['pacman', '-Qlq']).splitlines()
        elif self.family == 'fedora':
            lines = self.out(['rpm', '-qa', '--qf', '[%{FILENAMES}\n]']).splitlines()
        else:
            lines = self.out(['sh', '-c', 'cat /var/lib/dpkg/info/*.list']).splitlines()
        return {os.path.normpath(line) for line in lines if line.startswith('/')}

    def removable(self, name, group):
        """True when removing `name` alone would remove nothing outside `group`."""
        if self.family == 'arch':
            return self.run(['pacman', '-Rp', name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
        if self.family == 'fedora':
            return self.run(['rpm', '-e', '--test', name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
        # dpkg, not apt: apt-get purge keeps a dependency satisfied by installing another provider of it (Ubuntu
        # 26.04 swapped dconf for xfconf), and an uninstall must never install anything.
        return self.run(['dpkg', '--dry-run', '--purge', name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                        env=dict(os.environ, LC_ALL='C')).returncode == 0

    def remove_one(self, name, log=None):
        command = {'arch': ['pacman', '-R', '--noconfirm', name], 'fedora': ['rpm', '-e', name],
                   'debian': ['dpkg', '--purge', name]}[self.family]
        self.run(command, check=True, env=dict(os.environ, DEBIAN_FRONTEND='noninteractive'), stdin=subprocess.DEVNULL,
                 stdout=log, stderr=log)

    def remove_added(self, added, log=None):
        """Remove packages we added, leaves first, never one that something else still needs."""
        left = [name for name in added if name in self.installed()]
        while left:
            progress = False
            for name in list(left):
                if self.removable(name, left):
                    self.remove_one(name, log)
                    left.remove(name)
                    progress = True
            if not progress:
                break
            left = [name for name in left if name in self.installed()]
        # Dependency cycles (freetype2 <-> harfbuzz) never free a single package: remove the rest together,
        # minus whatever something outside the group still needs.
        while left:
            blocked = self.bulk_blockers(left)
            if not blocked:
                self.remove_bulk(left, log)
                break
            if not blocked & set(left):
                break
            left = [name for name in left if name not in blocked]
        return sorted(set(added) & self.installed())  # still needed by something the user installed

    def bulk_blockers(self, names):
        """Members of `names` that cannot go because a package outside it needs them; empty when all can go."""
        env = dict(os.environ, LC_ALL='C')
        if self.family == 'arch':
            result = self.run(['pacman', '-Rp', '--print-format', '%n', *names], stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, text=True, env=env)
            return set() if result.returncode == 0 else set(re.findall(r'removing (\S+) breaks dependency', result.stderr))
        if self.family == 'fedora':
            result = self.run(['rpm', '-e', '--test', *names], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)
            if result.returncode == 0:
                return set()
            blocked = set()
            for capability in re.findall(r'(?m)^\s+(\S+(?: [<>=]+ \S+)?) is needed by', result.stderr):
                blocked |= set(self.out(['rpm', '-q', '--whatprovides', '--qf', '%{NAME}\n', capability.split()[0]]).split())
            return blocked or {'?'}
        result = self.run(['dpkg', '--dry-run', '--purge', *names], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          text=True, env=env)
        return set() if result.returncode == 0 else (set(re.findall(r'prevent removal of (\S+?):', result.stderr)) or {'?'})

    def remove_bulk(self, names, log=None):
        command = {'arch': ['pacman', '-R', '--noconfirm', *names], 'fedora': ['rpm', '-e', *names],
                   'debian': ['dpkg', '--purge', *names]}[self.family]
        self.run(command, check=True, env=dict(os.environ, DEBIAN_FRONTEND='noninteractive'), stdin=subprocess.DEVNULL,
                 stdout=log, stderr=log)


def service_state(name, run=subprocess.run, user=None):
    command = ['systemctl', 'is-enabled', name] if user is None else ['systemctl', '--user', '-M', user+'@', 'is-enabled', name]
    return run(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True).stdout.strip() or 'missing'


# Indexes that package hooks write and no package owns: a removed tool leaves its index behind.
GENERATED = {
    '/usr/share/applications/mimeinfo.cache': ['update-desktop-database', '-q', '/usr/share/applications'],
    '/usr/share/applications/intent.cache': ['update-desktop-database', '-q', '/usr/share/applications'],
    '/usr/share/icons/hicolor/icon-theme.cache': ['gtk-update-icon-cache', '-q', '-t', '-f', '/usr/share/icons/hicolor'],
    '/usr/share/glib-2.0/schemas/gschemas.compiled': ['glib-compile-schemas', '/usr/share/glib-2.0/schemas'],
    '/usr/lib/gdk-pixbuf-2.0/2.10.0/loaders.cache': ['gdk-pixbuf-query-loaders', '--update-cache'],
    '/usr/share/info/dir': None,
    '/usr/share/mime/mime.cache': ['update-mime-database', '/usr/share/mime'],
}
# Indexes that fill a whole folder another package may own (systemd ships one MIME file): with the tool gone,
# every generated file goes, but not the sources other packages put there.
GENERATED_TREES = {'/usr/share/mime/mime.cache': ('/usr/share/mime', ('packages',))}


class System:
    OWNED_MINIMUM = 1000  # any real system's packages own far more paths

    def __init__(self, plan, host, root=Path('/'), run=subprocess.run, log=None):
        self.plan, self.host, self.root, self.run, self.log = plan, host, Path(root), run, log
        self.receipt = Receipt(self.root, run=run)
        self.family = host['family']
        self.packages = Packages(self.family, run, root)
        self.user = plan['user']
        self.uid = pwd.getpwnam(self.user).pw_uid if root == Path('/') else plan.get('uid', 1000)

    # Packages and services --------------------------------------------
    def rebuild_hwdb(self):
        """The hardware database is compiled from package files; removal leaves it with their rules."""
        if not (self.root/'usr/bin/systemd-hwdb').exists():
            return
        for path, args in (('etc/udev/hwdb.bin', []), ('usr/lib/udev/hwdb.bin', ['--usr'])):
            if (self.root/path).exists():
                self.run(['systemd-hwdb', 'update', *args], check=False, stdout=self.log, stderr=self.log)

    def selinux_modules(self):
        """Installed SELinux modules as "priority name"; packages install theirs at priority 200."""
        if not (self.root/'usr/sbin/semodule').exists():
            return []
        out = self.packages.out(['semodule', '--list-modules=full'])
        return sorted(' '.join(line.split()[:2]) for line in out.splitlines() if len(line.split()) >= 2)

    def selinux_leftovers(self, entry):
        """Modules that packages added and their removal left installed (flatpak-selinux does)."""
        if 'selinux_before' not in entry:
            return
        for module in sorted(set(self.selinux_modules()) - set(entry['selinux_before'])):
            priority, name = module.split()
            if priority == '200':
                self.run(['semodule', '-X', '200', '-r', name], check=False, stdout=self.log, stderr=self.log)
        # Fedora package scriptlets delete the generated /var/run → /run module and fail to rebuild it, which
        # drops labels such as /run/pasta.pid. Rebuild it with the distribution's own tool.
        converter = '/usr/libexec/selinux/varrun-convert.sh'
        if ('400 extra_varrun' in entry['selinux_before'] and '400 extra_varrun' not in self.selinux_modules()
                and (self.root/converter.lstrip('/')).exists()):
            config = self.root/'etc/selinux/config'
            text = config.read_text() if config.exists() else ''
            policy = ini_get('[selinux]\n'+text, 'selinux', 'SELINUXTYPE') or 'targeted'
            self.run([converter, policy], check=False, stdout=self.log, stderr=self.log)

    def generated(self):
        found = {path for path in GENERATED if (self.root/path.lstrip('/')).exists()}
        # Any icon theme's cache: GTK's hook writes one for every theme installed while it is there.
        found |= {'/'+str(p.relative_to(self.root)) for p in (self.root/'usr/share/icons').glob('*/icon-theme.cache')}
        return sorted(found)

    @staticmethod
    def generated_tool(path):
        if path in GENERATED:
            return GENERATED[path]
        if re.fullmatch(r'/usr/share/icons/[^/]+/icon-theme\.cache', path):
            return ['gtk-update-icon-cache', '-q', '-t', '-f', os.path.dirname(path)]
        return None

    def generated_leftovers(self, entry):
        """Indexes that appeared with the install: rebuilt by their tool if it stays, else deleted."""
        if 'generated_before' not in entry:
            return
        rebuilt = []
        for path in sorted(set(self.generated()) - set(entry['generated_before'])):
            tool = self.generated_tool(path)
            if tool and (self.root/'usr/bin'/tool[0]).exists():
                if tool not in rebuilt:
                    rebuilt.append(tool)
                    self.run(tool, stdout=self.log, stderr=self.log, check=False)
            elif path in GENERATED_TREES:
                self.clear_generated_tree(*GENERATED_TREES[path], entry.get('started', entry.get('time', 0)))
            else:
                (self.root/path.lstrip('/')).unlink(missing_ok=True)

    def clear_generated_tree(self, folder, sources, since):
        owned = self.packages.owned_all()
        if len(owned) < self.OWNED_MINIMUM:
            return
        base = self.root/folder.lstrip('/')
        for current, dirs, names in os.walk(base, topdown=False):
            relative = os.path.relpath(current, base)
            if relative.split(os.sep)[0] in sources:
                continue
            for name in names:
                target = Path(current)/name
                path = '/'+os.path.relpath(target, self.root)
                if path not in owned and target.lstat().st_ctime >= since:
                    target.unlink()
            path = '/'+os.path.relpath(current, self.root)
            if current != str(base) and path not in owned and not any(Path(current).iterdir()):
                os.rmdir(current)

    def state_entries(self):
        """Second-level entries of /etc and /var/lib: where packages leave configuration and state."""
        found = set()
        for top in ('etc', 'var/lib'):
            base = self.root/top
            for child in base.iterdir() if base.is_dir() else ():
                found.add('/'+str(child.relative_to(self.root)))
        return found

    def install_packages(self):
        names = package_names(self.family, wanted_groups(self.plan, self.host))
        self.recorded_install(names)

    FOLDER_ROOTS = ('usr', 'etc', 'opt', 'var/lib')
    FOLDER_SKIP = {'containers', 'docker', 'flatpak', 'snapd', 'machines', 'libvirt', 'lxd', 'lxc', 'quickintosh'}

    def save_folders(self):
        """Every system folder before packages come: a removed package can leave an empty folder that a package
        still installed owns (rpm keeps it), and only this list tells whether the install made it."""
        found = []
        for top in self.FOLDER_ROOTS:
            for folder, children, _ in os.walk(self.root/top):
                relative = os.path.relpath(folder, self.root)
                found.append('/'+relative)
                if relative == 'var/lib':  # container and VM stores: huge, and no package folder lives there
                    children[:] = [c for c in children if c not in self.FOLDER_SKIP]
        self.receipt.dir.mkdir(parents=True, exist_ok=True)
        path = self.receipt.dir/f'folders-{time.time_ns()}.gz'
        path.write_bytes(gzip.compress('\n'.join(sorted(found)).encode()))
        path.chmod(0o600)
        return '/'+str(path.relative_to(self.root))

    def forget_folders(self, entry):
        if entry.get('folders_before'):
            (self.root/entry['folders_before'].lstrip('/')).unlink(missing_ok=True)

    def saved_folders(self, entry):
        path = self.root/entry.get('folders_before', '/nonexistent').lstrip('/')
        return set(gzip.decompress(path.read_bytes()).decode().splitlines()) if path.is_file() else None

    def recorded_install(self, names, upgrade=True):
        """Install packages, recorded before anything changes: an install killed halfway (a lost connection, a
        restart) still leaves a receipt entry, and the uninstall works out what was added from the list kept.
        Every install takes all its lists of what was there before: the uninstall's cleanup only judges against them."""
        installed = self.packages.installed()
        # Asking for a package that is there makes it the person's (apt, dnf): its reason comes back with the uninstall.
        reasons = {n: r for n, r in self.packages.reasons().items() if n in set(names)}
        entry = self.receipt.record(kind='packages', installed_before=sorted(installed), folders_before=self.save_folders(),
                                    reasons_before=reasons, script_folders=self.script_folders(),
                                    started=time.time() - 1,  # file times are coarser than the clock on some filesystems
                                    state_before=sorted(self.state_entries()), accounts_before=self.accounts(),
                                    generated_before=self.generated(), selinux_before=self.selinux_modules())
        try:
            self.packages.install(names, upgrade=upgrade, log=self.log)
        finally:
            added = sorted(self.packages.installed() - installed)  # includes dependencies pulled in
            if added:
                self.receipt.update(entry, added=added)
            else:
                self.receipt.drop(entry)
                self.forget_folders(entry)

    def accounts(self):
        """System users and groups by name (packages create some through sysusers)."""
        names = {}
        for kind, file in (('user', 'etc/passwd'), ('group', 'etc/group')):
            path = self.root/file
            names[kind] = sorted(line.split(':')[0] for line in path.read_text().splitlines() if ':' in line) if path.is_file() else []
        return names

    def declared_accounts(self):
        """Users and groups some installed package still declares in sysusers.d."""
        declared = set()
        for folder in ('usr/lib/sysusers.d', 'etc/sysusers.d'):
            for conf in (self.root/folder).glob('*.conf'):
                for line in conf.read_text(errors='replace').splitlines():
                    parts = line.split()
                    if len(parts) >= 2 and parts[0] in ('u', 'g', 'u!'):
                        declared.add(parts[1])
        return declared

    def remove_accounts(self, entry):
        """Drop system users and groups the install created that no remaining package declares."""
        before = entry.get('accounts_before')
        if not before:
            return
        declared = self.declared_accounts()
        for kind, tool in (('user', 'userdel'), ('group', 'groupdel')):
            now = self.accounts()  # userdel also drops the user's own group
            for name in sorted(set(now[kind]) - set(before[kind]) - declared):
                if kind == 'user' and name == self.user:
                    continue
                result = self.run([tool, name], check=False, stdout=self.log, stderr=self.log)
                if kind == 'user' and result.returncode == 8:  # in use: a daemon of a removed package still runs as it
                    self.run(['pkill', '-KILL', '-u', name], check=False, stdout=self.log, stderr=self.log)
                    time.sleep(1)
                    self.run([tool, name], check=False, stdout=self.log, stderr=self.log)

    def stop_units(self, files):
        """Daemons of removed packages keep running (and keep their users busy) until stopped.
        A unit whose file is gone belonged to a removed package; kept packages still have theirs."""
        units = sorted({Path(f).name for f in files if re.search(r'/systemd/system/[^/]+\.(service|socket|timer)$', f)
                        and not (self.root/f.lstrip('/')).exists()})
        for unit in units:  # one by one: systemctl refuses the whole list when one unit is not loaded
            self.run(['systemctl', 'stop', unit], check=False, stdout=self.log, stderr=self.log)

    def tmpfiles_folders(self, files):
        """Folders the packages' systemd-tmpfiles rules create (LightDM's /var/lib/lightdm-data): never in their file lists."""
        folders = set()
        for path in files:
            if re.fullmatch(r'/usr/lib/tmpfiles\.d/[^/]+\.conf', path):
                try:
                    text = (self.root/path.lstrip('/')).read_text(errors='replace')
                except OSError:
                    continue
                for line in text.splitlines():
                    parts = line.split()
                    if len(parts) >= 2 and parts[0].rstrip('!-') in ('d', 'D', 'v', 'q', 'Q') and parts[1].startswith('/'):
                        folders.add(os.path.normpath(parts[1]))
        return folders

    # Purge scripts empty these away though another package owns them (dh_apparmor: "rmdir /etc/apparmor.d/disable").
    SCRIPT_EMPTIED = ('/etc/apparmor.d', '/etc/apparmor.d/disable', '/etc/apparmor.d/force-complain', '/etc/apparmor.d/local')

    def script_folders(self):
        """Which of those folders are there now (kept in each entry: Mint's apparmor owns one its image never had)."""
        return [p for p in self.SCRIPT_EMPTIED if (self.root/p.lstrip('/')).is_dir()]

    def restore_owned_folders(self, existed=None):
        """Folders an installed package owns that a removal's scripts took: made again, as the package has them, if
        they were there before (existed; entries older than that list judge by ownership alone)."""
        missing = [p for p in self.SCRIPT_EMPTIED if not (self.root/p.lstrip('/')).exists()
                   and (existed is None or p in existed)]
        if not missing:
            return
        owned = self.packages.owned_all()
        for path in missing:
            if path in owned:
                (self.root/path.lstrip('/')).mkdir(mode=0o755, parents=True, exist_ok=True)

    def leftovers(self, entry, removed, declared=()):
        """Configuration and state folders that removed packages created and left behind."""
        owned = set()
        for line in [*self.packages.files(removed), *declared]:
            parts = Path(line).parts
            for depth, top in ((2, ('etc',)), (3, ('var', 'lib'))):
                if len(parts) > depth and parts[1:depth] == top:
                    owned.add('/'+'/'.join(parts[1:depth+1]))
        if 'state_before' not in entry:
            return []  # no list of what was there before: judge nothing (a missing list once meant all of /etc)
        names = set(removed)
        gone = []
        for path in sorted(self.state_entries() - set(entry['state_before'])):
            name = Path(path).name
            if path in owned or name in names:
                target = self.root/path.lstrip('/')
                shutil.rmtree(target) if target.is_dir() and not target.is_symlink() else target.unlink()
                gone.append(path)
        return gone

    def empty_new_folders(self, folders_before):
        """Empty folders in /usr that no package owns and that were not there before the install: what rpm leaves of
        a package another transaction removed meanwhile (a desktop removal takes a weak dependency the install
        brought), whose files the uninstall never saw."""
        if folders_before is None:
            return
        owned = self.packages.owned_all()
        if len(owned) < self.OWNED_MINIMUM:
            return
        for folder, children, files in os.walk(self.root/'usr', topdown=False):
            path = '/'+os.path.relpath(folder, self.root)
            if path.count('/') < 3 or path in folders_before or path in owned or os.path.islink(folder):
                continue
            try:
                if not any(os.scandir(folder)):
                    os.rmdir(folder)
            except OSError:
                pass

    def package_leftovers(self, files, since, folders_before=None):
        """What removed packages leave in their own folders: hook output (icon, MIME, dconf indexes), bytecode,
        links that enabled their units, and the folders that end up empty. Only paths no installed package
        owns and that appeared after the install; configuration someone edited (*.rpmsave, *.pacsave) stays."""
        owned = self.packages.owned_all()
        if len(owned) < self.OWNED_MINIMUM:
            return []  # the package database did not answer: judge nothing
        # Never a top folder (dpkg lists "/." and "/usr"): only inside a package's own folders.
        removed = {os.path.normpath(f) for f in files if f.startswith('/')}
        removed = {f for f in removed if f.count('/') >= 3}
        found = set()

        def walk(folder):
            for child in os.scandir(folder):
                path = '/'+os.path.relpath(child.path, self.root)
                if path in owned:
                    continue
                found.add(path)
                if child.is_dir(follow_symlinks=False):
                    walk(child.path)

        def made_by_install(folder):
            # Unowned folders were made to hold a package's files (rpm creates and keeps them). A folder another
            # package owns counts only when the list taken before the install shows it was not there.
            return folder not in owned or (folders_before is not None and folder not in folders_before)

        for path in removed:
            parent = os.path.dirname(path)
            while parent.count('/') >= 3 and made_by_install(parent) and parent not in found:
                if (self.root/parent.lstrip('/')).is_dir():
                    found.add(parent)
                parent = os.path.dirname(parent)
            target = self.root/path.lstrip('/')
            if path in owned or not (target.exists() or target.is_symlink()):
                continue
            found.add(path)
            if target.is_dir() and not target.is_symlink():
                walk(target)
        for pattern in ('etc/systemd/*/*.wants/*', 'etc/systemd/*/*.requires/*'):
            for link in self.root.glob(pattern):
                if link.is_symlink() and os.readlink(link) in removed:
                    found.add('/'+str(link.relative_to(self.root)))
        kept = []
        for path in sorted(found, key=lambda p: (-p.count('/'), p)):
            target = self.root/path.lstrip('/')
            try:
                info = target.lstat()
            except OSError:
                continue
            if target.is_dir() and not target.is_symlink():
                if not any(target.iterdir()):
                    target.rmdir()
            elif path.endswith(('.rpmsave', '.pacsave', '.dpkg-old', '.dpkg-bak')):
                kept.append(path)
            elif info.st_ctime >= since:
                target.unlink()
        return kept

    def enable(self, unit, now=True):
        was = service_state(unit, self.run)
        if was == 'enabled':
            return
        entry = self.receipt.record(kind='service', name=unit, was=was, now=now)
        before = self.unit_links()
        self.run(['systemctl', 'enable', *(['--now'] if now else []), unit], check=True, stdout=self.log, stderr=self.log)
        # systemctl disable leaves some links enable made (a template's aliases): the undo removes these exactly.
        self.receipt.update(entry, links=sorted(set(self.unit_links()) - set(before)))

    def disable(self, unit):
        if service_state(unit, self.run) != 'enabled':
            return
        entry = self.receipt.record(kind='service-off', name=unit)
        before = self.unit_links()
        self.run(['systemctl', 'disable', unit], check=True, stdout=self.log, stderr=self.log)
        # The undo puts back exactly these links: systemctl enable would add aliases the system never had.
        after = self.unit_links()
        self.receipt.update(entry, links={path: target for path, target in before.items() if path not in after})

    def unit_links(self):
        """Symlinks under /etc/systemd/system (enablement and aliases), path to target."""
        base = self.root/'etc/systemd/system'
        return {'/'+str(p.relative_to(self.root)): os.readlink(p) for p in base.rglob('*') if p.is_symlink()} if base.is_dir() else {}

    def classic_tty1(self):
        """Fedora 45 draws consoles with kmscon, whose logins run on a pseudo-terminal: no compositor can start
        there and the autostart never sees tty1. The text login needs agetty on tty1 (undone on uninstall)."""
        if not (self.root/'etc/systemd/system/getty.target.wants/kmsconvt@tty1.service').exists():
            return
        self.disable('kmsconvt@tty1.service')
        self.enable('getty@tty1.service', now=False)

    def services(self):
        if self.plan.get('apps', {}).get('bluetooth', True):
            self.enable('bluetooth.service')

    # Nix ----------------------------------------------------------------
    def nix_conf(self):
        kind = self.host['nix']['kind']
        return '/etc/nix/nix.custom.conf' if kind == 'determinate' else '/etc/nix/nix.conf'

    def binary_cache(self, url, key):
        changed = self.receipt.write_file('/etc/nix/quickintosh.conf',
                                          f'extra-substituters = {url}\nextra-trusted-public-keys = {key}\n')
        changed |= self.receipt.append_block(self.nix_conf(), '!include quickintosh.conf')
        if changed:
            self.run(['systemctl', 'try-restart', 'nix-daemon.service'], check=False)

    # Sandboxes ----------------------------------------------------------
    def apparmor(self):
        """Ubuntu 24.04+ and Mint block unprivileged user namespaces: allow them for Nix store programs only."""
        if not self.host.get('userns_restricted'):
            return
        self.receipt.write_file('/etc/apparmor.d/quickintosh-nix', APPARMOR)
        self.receipt.record(kind='apparmor', name='quickintosh-nix')
        self.run(['apparmor_parser', '-r', '/etc/apparmor.d/quickintosh-nix'], check=True, stdout=self.log, stderr=self.log)

    def selinux(self):
        """Distro Nix on Fedora: label the store and daemon socket. The official installer ships its own policy."""
        if not (self.family == 'fedora' and self.host.get('selinux') and self.host['nix']['kind'] in ('package', 'scripted')):
            return
        for spec, kind in (('/nix/store/[^/]+/s?bin(/.*)?', 'bin_t'), ('/nix/var/nix/daemon-socket(/.*)?', 'var_run_t')):
            self.receipt.record(kind='fcontext', name=spec)
            self.run(['semanage', 'fcontext', '-a', '-t', kind, spec], check=True, stdout=self.log, stderr=self.log)
        self.run(['restorecon', '-R', '/nix/store', '/nix/var/nix/daemon-socket'], check=False, stdout=self.log, stderr=self.log)

    # Session -------------------------------------------------------------
    def register_session(self, pam_policies):
        self.receipt.write_file('/usr/local/bin/start-quickintosh', START, 0o755)
        self.receipt.write_file('/usr/share/wayland-sessions/quickintosh.desktop', ENTRY)
        for name, text in pam_policies.items():
            self.receipt.write_file('/etc/pam.d/'+name, text)

    def default_session(self):
        """Make Quickintosh the session the login screen picks for this user."""
        mode = self.plan.get('desktop', 'default')
        if mode == 'add':
            return
        manager = self.host['display_manager']
        self.first_login_records()
        if manager in ('gdm', 'gdm3', 'lightdm', 'cosmic-greeter'):
            self.accounts_session()
        elif manager == 'sddm':
            self.ini_key('/var/lib/sddm/state.conf', 'Last', 'Session', '/usr/share/wayland-sessions/quickintosh.desktop')
        elif manager == 'plasmalogin':
            self.ini_key('/var/lib/plasmalogin/state.conf', 'Last', 'Session', '/usr/share/wayland-sessions/quickintosh.desktop')
            self.accounts_session()
        elif manager == 'greetd':
            self.greetd_session()  # its one file holds the automatic login too
        elif manager == 'none':
            self.tty_autostart()
        if self.plan.get('autologin'):
            self.autologin(manager)

    GREETD = '/etc/greetd/config.toml'
    START_COMMAND = '/usr/local/bin/start-quickintosh'

    def greetd_session(self):
        """greetd starts Quickintosh: at boot when it signs someone in ([initial_session]: asked for, or already so,
        as Omarchy does on an encrypted disk), and from a login screen that takes the command to start. Omarchy's
        login screen always starts Omarchy: with a sign-in at boot it stays, as the way back; without one, the
        password is asked by agreety (greetd's own), which then starts Quickintosh."""
        import tomllib
        target = self.root/self.GREETD.lstrip('/')
        text = target.read_text() if target.is_file() else ''
        try:
            config = tomllib.loads(text)
        except tomllib.TOMLDecodeError:
            return  # not ours to rewrite
        sections = {}
        autologin = self.plan.get('autologin') or 'initial_session' in config
        if autologin:
            sections['initial_session'] = {'command': self.START_COMMAND, 'user': self.user}
        greeter = config.get('default_session', {})
        command = greeter.get('command', '')
        takes = re.compile(r'(--cmd[ =])("[^"]*"|\'[^\']*\'|\S+)')
        if takes.search(command):
            new = takes.sub(lambda m: m[1].replace('=', ' ')+self.START_COMMAND, command, count=1)
        elif not autologin and (self.root/'usr/bin/agreety').exists():
            new = f'agreety --cmd {self.START_COMMAND}'
        else:
            new = command
        if new != command:
            sections['default_session'] = {'command': new, 'user': greeter.get('user', 'greeter')}
        if sections:
            self.receipt.write_file(self.GREETD, toml_sections(text, sections))

    def first_login_records(self):
        """What a user's first login on screen creates. When that first login is Quickintosh's (or setting its
        session creates them), the uninstall takes them away again."""
        paths = [f'/var/lib/AccountsService/users/{self.user}', f'/var/lib/lightdm-data/{self.user}']
        missing = [p for p in paths if not os.path.lexists(self.root/p.lstrip('/'))]
        if missing:
            self.receipt.record(kind='login-records', missing=missing)

    def accounts_session(self):
        path = f'/org/freedesktop/Accounts/User{self.uid}'
        for prop, method in (('Session', 'SetSession'), ('XSession', 'SetXSession')):
            was = self.run(['busctl', 'get-property', 'org.freedesktop.Accounts', path, 'org.freedesktop.Accounts.User', prop],
                           stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True).stdout.strip()
            was = was[3:-1] if was.startswith('s "') else ''
            if was == 'quickintosh':
                continue
            self.receipt.record(kind='accounts', name=method, path=path, was=was)
            self.run(['busctl', 'call', 'org.freedesktop.Accounts', path, 'org.freedesktop.Accounts.User', method, 's', 'quickintosh'],
                     check=True, stdout=self.log, stderr=self.log)

    def ini_key(self, file, section, key, value):
        target = self.root/file.lstrip('/')
        text = target.read_text() if target.is_file() else ''
        was = ini_get(text, section, key)
        if was == value:
            return
        self.receipt.record(kind='ini', path=file, section=section, key=key, was=was, value=value, created=not target.exists())
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(ini_set(text, section, key, value))

    def tty_autostart(self):
        """No login manager: start Quickintosh after a text login on the first console."""
        self.classic_tty1()
        home = Path(pwd.getpwnam(self.user).pw_dir) if self.root == Path('/') else Path('/home')/self.user
        profile = home/'.bash_profile'
        if not (self.root/str(profile).lstrip('/')).exists() and (self.root/str(home/'.profile').lstrip('/')).exists():
            profile = home/'.profile'
        self.receipt.append_block(str(profile), TTY_AUTOSTART)

    def join_group(self, group):
        """Add the user to a group, creating it if needed; both are undone on uninstall."""
        path = self.root/'etc/group'
        lines = path.read_text().splitlines() if path.is_file() else []
        found = next((line.split(':') for line in lines if line.split(':')[0] == group), None)
        if found and self.user in found[3].split(','):
            return
        if not found:
            self.receipt.record(kind='group-created', name=group)
            self.run(['groupadd', '--system', group], check=True, stdout=self.log, stderr=self.log)
        self.receipt.record(kind='group-member', name=group, user=self.user)
        self.run(['gpasswd', '--add', self.user, group], check=True, stdout=self.log, stderr=self.log)

    def autologin(self, manager):
        user = self.user
        if manager in ('gdm', 'gdm3'):
            conf = '/etc/gdm3/custom.conf' if manager == 'gdm3' else '/etc/gdm/custom.conf'
            self.ini_key(conf, 'daemon', 'AutomaticLoginEnable', 'True')
            self.ini_key(conf, 'daemon', 'AutomaticLogin', user)
        elif manager == 'lightdm':
            self.receipt.write_file('/etc/lightdm/lightdm.conf.d/90-quickintosh.conf',
                                    f'[Seat:*]\nautologin-user={user}\nautologin-session=quickintosh\n')
            if self.family == 'arch':
                # Arch's pam.d/lightdm-autologin skips the password only for members of this group.
                self.join_group('autologin')
        elif manager in ('sddm', 'plasmalogin'):
            directory = '/etc/sddm.conf.d' if manager == 'sddm' else '/etc/plasmalogin.conf.d'
            self.receipt.write_file(directory+'/90-quickintosh.conf', f'[Autologin]\nUser={user}\nSession=quickintosh\n')
        elif manager == 'none':
            self.receipt.write_file('/etc/systemd/system/getty@tty1.service.d/90-quickintosh.conf',
                                    '[Service]\nExecStart=\nExecStart=-/sbin/agetty -o "-p -f -- \\\\u" --noclear --autologin '
                                    + user + ' %I $TERM\n')

    # Uninstall ------------------------------------------------------------
    def handlers(self):
        def group_member(entry, notes):
            self.run(['gpasswd', '--delete', entry['user'], entry['name']], check=False, stdout=self.log, stderr=self.log)

        def group_created(entry, notes):
            self.run(['groupdel', entry['name']], check=False, stdout=self.log, stderr=self.log)

        def packages(entry, notes):
            if 'added' not in entry:  # the install was stopped before it finished
                entry['added'] = sorted(self.packages.installed() - set(entry['installed_before']))
            files = self.packages.files([n for n in entry['added'] if n in self.packages.installed()])
            declared = self.tmpfiles_folders(files)  # read before the removal takes these files
            listing = self.packages.files
            self.packages.files = lambda names, cached=files: cached  # lists are gone after removal
            try:
                kept = self.packages.remove_added(entry['added'], self.log)
                removed = [n for n in entry['added'] if n not in kept]
                self.restore_owned_folders(entry.get('script_folders'))
                there = self.packages.installed()
                self.packages.set_reasons({n: r for n, r in entry.get('reasons_before', {}).items() if n in there}, self.log)
                self.stop_units(files)
                self.leftovers(entry, removed, declared)
                self.generated_leftovers(entry)
                self.selinux_leftovers(entry)
                if removed:
                    self.rebuild_hwdb()
                for path in self.package_leftovers(files, entry.get('started', entry.get('time', 0)), self.saved_folders(entry)):
                    notes.append(f'kept {path}: settings someone changed')
                self.empty_new_folders(self.saved_folders(entry))
                self.remove_accounts(entry)
                self.forget_folders(entry)  # last: a failed step above keeps it for the next try
            finally:
                self.packages.files = listing  # another install in the receipt lists its own files
            if kept:
                notes.append('kept packages still needed by other software: '+' '.join(kept))

        def service(entry, notes):
            if entry['was'] in ('disabled', 'missing', 'static', 'indirect'):
                # A console started later (now=False) may be running the uninstall itself: it stops at restart.
                now = ['--now'] if entry.get('now', True) else []
                self.run(['systemctl', 'disable', *now, entry['name']], check=False, stdout=self.log, stderr=self.log)
                for path in entry.get('links', []):
                    link = self.root/path.lstrip('/')
                    if link.is_symlink():
                        link.unlink()
            elif entry['was'] == 'masked':
                self.run(['systemctl', 'mask', entry['name']], check=False)

        def service_off(entry, notes):
            if 'links' not in entry:  # older receipts
                self.run(['systemctl', 'enable', entry['name']], check=False, stdout=self.log, stderr=self.log)
                return
            for path, target in entry['links'].items():
                link = self.root/path.lstrip('/')
                if not (link.exists() or link.is_symlink()):
                    link.parent.mkdir(parents=True, exist_ok=True)
                    link.symlink_to(target)
            self.run(['systemctl', 'daemon-reload'], check=False, stdout=self.log, stderr=self.log)

        def login_records(entry, notes):
            for path in entry['missing']:
                target = self.root/path.lstrip('/')
                if target.is_file() and not target.is_symlink():
                    target.unlink()
                elif target.is_dir() and not target.is_symlink() and not any(target.iterdir()):
                    target.rmdir()

        def accounts(entry, notes):
            self.run(['busctl', 'call', 'org.freedesktop.Accounts', entry['path'], 'org.freedesktop.Accounts.User',
                      entry['name'], 's', entry['was']], check=True, stdout=self.log, stderr=self.log)

        def ini(entry, notes):
            target = self.root/entry['path'].lstrip('/')
            if not target.is_file():
                return
            text = target.read_text()
            if ini_get(text, entry['section'], entry['key']) != entry['value']:
                notes.append(f'kept {entry["path"]} {entry["key"]}: changed after install')
                return
            text = ini_set(text, entry['section'], entry['key'], entry['was'])
            if entry.get('created') and not re.sub(r'\[[^\]]*\]', '', text).strip():
                target.unlink()
            else:
                target.write_text(text)

        def apparmor(entry, notes):
            self.run(['apparmor_parser', '-R', '/etc/apparmor.d/'+entry['name']], check=False, stdout=self.log, stderr=self.log)

        def fcontext(entry, notes):
            self.run(['semanage', 'fcontext', '-d', entry['name']], check=False, stdout=self.log, stderr=self.log)

        def nix_installer(entry, notes):
            binary = self.root/'nix/nix-installer'
            if binary.exists():
                self.run([str(binary), 'uninstall', '--no-confirm'], check=True, stdout=self.log, stderr=self.log)
            # Nix's uninstaller also deletes some shared folders that existed before it (/etc/tmpfiles.d).
            for folder in entry.get('dirs', []):
                (self.root/folder.lstrip('/')).mkdir(mode=0o755, parents=True, exist_ok=True)
            # ...and leaves root's own Nix files, created by our downloads as root.
            existing = set(entry.get('root_existing', []))
            for path in ROOT_NIX:
                target = self.root/path.lstrip('/')
                if path in existing or not (target.exists() or target.is_symlink()):
                    continue
                if target.is_dir() and not target.is_symlink():
                    if path in ROOT_NIX_PARENTS:
                        try:
                            target.rmdir()
                        except OSError:
                            pass
                    else:
                        shutil.rmtree(target)
                else:
                    target.unlink()

        import desktops
        return {'packages': packages, 'service': service, 'service-off': service_off, 'login-records': login_records,
                'accounts': accounts, 'ini': ini, 'apparmor': apparmor,
                'fcontext': fcontext, 'nix-installer': nix_installer, 'group-member': group_member,
                'group-created': group_created, **desktops.handlers(self)}

    def uninstall(self):
        return self.receipt.undo(self.handlers())


# Root's Nix files, then the parents they may have created (removed only when empty).
ROOT_NIX_PARENTS = ('/root/.local/state', '/root/.local', '/root/.cache')
ROOT_NIX = ('/root/.nix-defexpr', '/root/.nix-channels', '/root/.nix-profile', '/root/.cache/nix', '/root/.local/state/nix',
            *ROOT_NIX_PARENTS)


def toml_sections(text, sections):
    """The TOML text with these tables ({name: {key: str}}) in place of their old ones, other text kept as it was."""
    out, skip = [], False
    for line in text.splitlines(True):
        header = re.match(r'^\s*\[([^\]]+)\]\s*$', line)
        if header:
            skip = header[1].strip() in sections
        if not skip:
            out.append(line)
    body = ''.join(out).rstrip('\n')
    for name, keys in sections.items():
        table = ''.join(f'{key} = {json.dumps(value)}\n' for key, value in keys.items())
        body += ('\n\n' if body else '') + f'[{name}]\n' + table
    return body + ('' if body.endswith('\n') else '\n')


def ini_get(text, section, key):
    current = None
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith('[') and stripped.endswith(']'):
            current = stripped[1:-1]
        elif current == section and '=' in stripped and not stripped.startswith(('#', ';')):
            name, _, value = stripped.partition('=')
            if name.strip() == key:
                return value.strip()
    return None


def ini_set(text, section, key, value):
    """Set (or with value None, delete) one key, keeping every other line and comment."""
    lines = text.splitlines()
    current, start, found = None, None, False
    for index, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith('[') and stripped.endswith(']'):
            current = stripped[1:-1]
            if current == section:
                start = index
        elif current == section and '=' in stripped and not stripped.startswith(('#', ';')) \
                and stripped.partition('=')[0].strip() == key:
            if value is None:
                lines[index] = None
            else:
                lines[index] = f'{key}={value}'
            found = True
    lines = [line for line in lines if line is not None]
    if not found and value is not None:
        if start is None:
            if lines and lines[-1].strip():
                lines.append('')
            lines += [f'[{section}]', f'{key}={value}']
        else:
            lines.insert(start+1, f'{key}={value}')
    return '\n'.join(lines)+'\n' if lines else ''


# START and ENTRY must stay byte-identical to arch/register.py: the Settings updater rewrites them.
START = """#!/bin/sh
# Quickintosh login
if [ "$(id -u)" = 0 ] || [ ! -x "$HOME/.local/bin/start-quickintosh" ]; then
    echo 'Install Quickintosh for this account first.' >&2
    exit 1
fi
if [ -e /var/lib/quickintosh/uninstalling ]; then
    echo 'Quickintosh is being uninstalled.' >&2
    exit 1
fi
exec "$HOME/.local/bin/start-quickintosh"
"""
ENTRY = """[Desktop Entry]
Name=Quickintosh
Type=Application
Exec=/usr/local/bin/start-quickintosh
DesktopNames=Quickintosh;Hyprland;
"""
# The uninstall marker keeps an automatic text login from starting the desktop it is removing.
TTY_AUTOSTART = """if [ -z "${WAYLAND_DISPLAY:-}${DISPLAY:-}" ] && [ "$(tty)" = /dev/tty1 ] && [ -x /usr/local/bin/start-quickintosh ] &&
   [ ! -e /var/lib/quickintosh/uninstalling ]; then
    exec /usr/local/bin/start-quickintosh
fi"""
APPARMOR = """# Quickintosh: Nix store programs may create user namespaces (sandboxes of Spotify, Discord, browsers).
abi <abi/4.0>,
include <tunables/global>

profile quickintosh-nix /nix/store/** flags=(unconfined) {
  userns,
  include if exists <local/quickintosh-nix>
}
"""
