"""Installer engine tests: fake system roots only, never the running host."""
import json
import re
import shutil
import os
import sys
import subprocess
import tempfile
import time
import unittest
import unittest.mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'installer/engine'))
import detect  # noqa: E402
from receipt import Receipt, BEGIN  # noqa: E402

RELEASES = {
    'arch': 'NAME="Arch Linux"\nID=arch\n',
    'omarchy': 'NAME="Omarchy"\nID=omarchy\nID_LIKE=arch\nVERSION_ID=4.6.1\n',
    'endeavouros': 'ID=endeavouros\nID_LIKE=arch\n',
    'fedora': 'NAME="Fedora Linux"\nID=fedora\nVERSION_ID=45\n',
    'ubuntu': 'ID=ubuntu\nID_LIKE=debian\nVERSION_ID="24.04"\n',
    'mint': 'NAME="Linux Mint"\nID=linuxmint\nID_LIKE="ubuntu debian"\nVERSION_ID="22.3"\n',
    'debian': 'ID=debian\n',
    'nixos': 'ID=nixos\n',
    'opensuse': 'ID="opensuse-tumbleweed"\nID_LIKE="opensuse suse"\n',
}
EXPECTED = {'arch': 'arch', 'omarchy': 'arch', 'endeavouros': 'arch', 'fedora': 'fedora', 'ubuntu': 'debian',
            'mint': 'debian', 'debian': 'debian', 'nixos': 'nixos', 'opensuse': None}


class Root(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def put(self, path, text='', mode=0o644):
        target = self.root/path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)
        target.chmod(mode)
        return target


class Detect(Root):
    def test_family_for_every_supported_release(self):
        for name, text in RELEASES.items():
            self.put('etc/os-release', text)
            self.assertEqual(detect.family(detect.os_release(self.root)), EXPECTED[name], name)

    def test_usr_lib_os_release_fallback(self):
        self.put('usr/lib/os-release', RELEASES['fedora'])
        self.assertEqual(detect.family(detect.os_release(self.root)), 'fedora')

    def test_desktops_from_session_files_excluding_ours(self):
        for name in ('gnome.desktop', 'gnome-xorg.desktop', 'ubuntu.desktop'):
            self.put('usr/share/wayland-sessions/'+name, '[Desktop Entry]\n')
        self.put('usr/share/xsessions/cinnamon.desktop', '[Desktop Entry]\n')
        self.put('usr/share/wayland-sessions/quickintosh.desktop', '[Desktop Entry]\n')
        self.put('usr/share/xsessions/weird.desktop', '[Desktop Entry]\nDesktopNames=Pantheon;\n')
        found = detect.desktops(self.root)
        self.assertEqual(sorted(found), ['cinnamon', 'gnome', 'pantheon'])
        self.assertEqual(len(found['gnome']), 3)

    def test_omarchy_is_a_desktop_even_without_session_file(self):
        self.put('etc/os-release', RELEASES['omarchy'])
        self.assertIn('omarchy', detect.desktops(self.root))

    def test_only_desktops_the_engine_can_remove_are_offered(self):
        self.put('etc/os-release', RELEASES['omarchy'])
        self.put('usr/share/wayland-sessions/gnome.desktop', '[Desktop Entry]\nName=GNOME\n')
        host = detect.host(self.root)
        self.assertEqual(sorted(host['desktops']), ['gnome', 'omarchy'])
        self.assertEqual(host['removable'], ['gnome'])

    def test_display_manager_from_alias_wants_or_none(self):
        self.assertEqual(detect.display_manager(self.root), 'none')
        wants = self.root/'etc/systemd/system/multi-user.target.wants'
        wants.mkdir(parents=True)
        (wants/'greetd.service').symlink_to('/usr/lib/systemd/system/greetd.service')
        self.assertEqual(detect.display_manager(self.root), 'none')  # its package is gone: a dangling link
        self.put('usr/lib/systemd/system/greetd.service', '[Service]')
        self.assertEqual(detect.display_manager(self.root), 'greetd')
        (self.root/'etc/systemd/system/display-manager.service').symlink_to('/usr/lib/systemd/system/gdm3.service')
        self.assertEqual(detect.display_manager(self.root), 'gdm3')

    def test_nix_kinds(self):
        self.assertEqual(detect.nix(self.root)['kind'], 'none')
        (self.root/'nix/store').mkdir(parents=True)
        self.assertEqual(detect.nix(self.root)['kind'], 'unknown')
        self.put('nix/var/nix/profiles/default/bin/nix')
        self.assertEqual(detect.nix(self.root)['kind'], 'scripted')
        self.put('nix/receipt.json', json.dumps({'version': '2.36.1'}))
        self.assertEqual(detect.nix(self.root), {'kind': 'nix-installer', 'version': '2.36.1'})
        self.put('etc/NIXOS')
        self.assertEqual(detect.nix(self.root)['kind'], 'nixos')

    def test_gpus_and_restrictions(self):
        self.put('sys/class/drm/card0/device/vendor', '0x8086\n')
        self.put('sys/class/drm/card1/device/vendor', '0x10de\n')
        self.put('proc/sys/kernel/apparmor_restrict_unprivileged_userns', '1\n')
        info = detect.host(self.root)
        self.assertEqual(info['gpus'], ['intel', 'nvidia'])
        self.assertTrue(info['userns_restricted'])
        self.assertFalse(info['selinux'])


class Journal(Root):
    def test_new_file_and_created_dirs_are_removed(self):
        r = Receipt(self.root)
        r.write_file('/etc/greetd/quickintosh.toml', 'x')
        r.write_file('/usr/local/bin/start-quickintosh', '#!/bin/sh\n', 0o755)
        self.put('usr/share/wayland-sessions/keep.desktop')
        r.write_file('/usr/share/wayland-sessions/quickintosh.desktop', '[Desktop Entry]\n')
        self.assertEqual(oct((self.root/'usr/local/bin/start-quickintosh').stat().st_mode & 0o777), '0o755')
        self.assertEqual(Receipt(self.root).undo(), [])
        self.assertFalse((self.root/'etc/greetd').exists())
        self.assertFalse((self.root/'usr/local').exists())
        self.assertTrue((self.root/'usr/share/wayland-sessions/keep.desktop').exists())
        self.assertFalse((self.root/'var/lib/quickintosh').exists())

    def test_replaced_file_is_restored_with_mode_and_symlink(self):
        self.put('etc/gdm/custom.conf', 'original\n', 0o600)
        link = self.root/'etc/systemd/system/display-manager.service'
        link.parent.mkdir(parents=True)
        link.symlink_to('/usr/lib/systemd/system/gdm.service')
        r = Receipt(self.root)
        r.write_file('/etc/gdm/custom.conf', 'ours\n')
        r.write_file('/etc/systemd/system/display-manager.service', 'not a link anymore')
        r.write_file('/etc/gdm/custom.conf', 'ours again\n')  # second write keeps the first original
        r.undo()
        self.assertEqual((self.root/'etc/gdm/custom.conf').read_text(), 'original\n')
        self.assertEqual((self.root/'etc/gdm/custom.conf').stat().st_mode & 0o777, 0o600)
        self.assertEqual(os.readlink(link), '/usr/lib/systemd/system/gdm.service')

    def test_file_edited_after_install_is_kept(self):
        r = Receipt(self.root)
        r.write_file('/etc/pam.d/quickintosh-lock', 'ours')
        (self.root/'etc/pam.d/quickintosh-lock').write_text('admin edit')
        notes = r.undo()
        self.assertIn('kept /etc/pam.d/quickintosh-lock', notes[0])
        self.assertEqual((self.root/'etc/pam.d/quickintosh-lock').read_text(), 'admin edit')

    def test_block_is_removed_without_touching_admin_lines(self):
        self.put('etc/nix/nix.conf', 'build-users-group = nixbld')  # no trailing newline
        r = Receipt(self.root)
        r.append_block('/etc/nix/nix.conf', '!include quickintosh.conf')
        r.append_block('/etc/nix/nix.conf', '!include quickintosh.conf')  # idempotent
        text = (self.root/'etc/nix/nix.conf').read_text()
        self.assertEqual(text.count(BEGIN), 1)
        with open(self.root/'etc/nix/nix.conf', 'a') as f:
            f.write('max-jobs = 2\n')
        r.undo()
        self.assertEqual((self.root/'etc/nix/nix.conf').read_text(), 'build-users-group = nixbld\nmax-jobs = 2\n')

    def test_block_in_new_file_removes_file(self):
        r = Receipt(self.root)
        r.append_block('/etc/sysctl.d/60-quickintosh.conf', 'a = 1')
        r.undo()
        self.assertFalse((self.root/'etc/sysctl.d/60-quickintosh.conf').exists())

    def test_removed_file_comes_back(self):
        self.put('home/u/.config/cinnamon/x.json', '{}')
        r = Receipt(self.root)
        r.remove_file('/home/u/.config/cinnamon/x.json')
        self.assertFalse((self.root/'home/u/.config/cinnamon/x.json').exists())
        r.undo()
        self.assertEqual((self.root/'home/u/.config/cinnamon/x.json').read_text(), '{}')

    def test_custom_kinds_and_failures_are_kept_for_retry(self):
        r = Receipt(self.root)
        r.record(kind='service', name='greetd', was='disabled')
        r.record(kind='packages', name='pacman', added=['greetd'])
        calls = []

        def fail(entry, notes):
            raise RuntimeError('pacman locked')
        notes = r.undo({'service': lambda e, n: calls.append(e['name']), 'packages': fail})
        self.assertEqual(calls, ['greetd'])
        self.assertIn('pacman locked', notes[0])
        self.assertEqual([e['kind'] for e in Receipt(self.root).data['entries']], ['packages'])



sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'arch'))
import pam_setup  # noqa: E402


class Pam(Root):
    def test_debian_common_auth_with_multiarch_modules(self):
        pamd = self.root/'etc/pam.d'
        modules = self.root/'usr/lib/x86_64-linux-gnu/security'
        self.put('etc/pam.d/common-auth', 'auth [success=1 default=ignore] pam_unix.so nullok\nauth requisite pam_deny.so\n@include common-extra\n')
        self.put('etc/pam.d/common-extra', 'auth optional pam_gnome_keyring.so\n')
        self.assertEqual(pam_setup.base_policy(pamd), 'common-auth')
        policies = pam_setup.build_policies(pamd, modules)
        self.assertIn('auth include quickintosh-common-auth', policies['quickintosh-lock'])
        self.assertIn(str(modules/'pam_unix.so'), policies['quickintosh-common-auth'])
        self.assertIn('@include quickintosh-common-extra', policies['quickintosh-common-auth'])
        self.assertIn(str(modules/'pam_gnome_keyring.so'), policies['quickintosh-common-extra'])

    def test_fedora_and_arch_keep_system_auth(self):
        self.put('usr/lib/pam.d/system-auth', 'auth sufficient pam_unix.so\n')  # vendor dir fallback
        self.assertEqual(pam_setup.base_policy(self.root/'etc/pam.d'), 'system-auth')



import subprocess  # noqa: E402
import system  # noqa: E402


class FakeHost:
    """A package database and systemd that only exist in memory."""
    def __init__(self, family='arch', installed=(), requires=None):
        self.family, self.db, self.requires = family, set(installed), requires or {}
        self.enabled, self.calls, self.accounts, self.files = set(), [], {}, {}
        self.groups, self.deps, self.explicit = {}, set(), set()
        self.modules = set()  # SELinux (priority, name)

    def __call__(self, args, **kw):
        self.calls.append(list(args))
        out, code = '', 0
        tool = args[0]
        if tool in ('pacman', 'rpm', 'dpkg-query') and args[1] in ('-Qq', '-qa', '-W'):
            out = '\n'.join(sorted(self.db)) if tool != 'dpkg-query' else \
                '\n'.join(f'{n}\tinstall ok installed' for n in sorted(self.db))
        elif tool == 'pacman' and args[1] in ('-Syu', '-S'):
            names = [a for a in args[2:] if not a.startswith('-')]
            for name in names:
                self.db.add(name)
                self.db.update(self.requires.get(name, []))
            self.explicit.update(names)  # pacman marks what it was asked for as explicitly installed
        elif (tool, args[1]) in (('pacman', '-Rp'), ('rpm', '-e')) and (args[1] == '-Rp' or args[2] == '--test'):
            names = [a for a in args[2:] if not a.startswith('-') and a != '%n']
            breaks = [(n, o) for n in names for o in self.db if o not in names and n in self.requires.get(o, [])]
            code = 1 if breaks else 0
            err = ''.join(f":: removing {n} breaks dependency '{n}' required by {o}\n" for n, o in breaks)
            if kw.get('check') and code:
                raise subprocess.CalledProcessError(code, args)
            return subprocess.CompletedProcess(args, code, '', err)
        elif tool == 'dpkg' and '--purge' in args:
            names = [a for a in args[1:] if not a.startswith('-')]
            breaks = [(n, o) for n in names for o in self.db if o not in names and n in self.requires.get(o, [])]
            code = 1 if breaks else 0
            err = ''.join(f'dpkg: dependency problems prevent removal of {n}:\n {o} depends on {n}.\n' for n, o in breaks)
            if not code and '--dry-run' not in args:
                self.db.difference_update(names)
            if kw.get('check') and code:
                raise subprocess.CalledProcessError(code, args)
            return subprocess.CompletedProcess(args, code, '', err)
        elif tool == 'apt-get' and args[1] == 'purge':
            self.db.difference_update(a for a in args[2:] if not a.startswith('-'))
        elif tool == 'apt-get' and args[1] == 'install':
            for name in [a for a in args[2:] if not a.startswith('-')]:
                self.db.add(name)
                self.db.update(self.requires.get(name, []))
        elif tool == 'pacman' and args[1] == '-R':
            for name in [a for a in args[2:] if not a.startswith('-')]:
                self.db.discard(name)
        elif tool == 'pacman' and args[1] == '-Sgq':
            out = '\n'.join(self.groups.get(args[2], []))
        elif tool == 'pacman' and args[1].startswith('-R') and 'n' in args[1] and '--print' in args:
            # Real pacman: "error: invalid option: '--nosave' and '--print' may not be used together".
            if kw.get('check'):
                raise subprocess.CalledProcessError(1, args)
            return subprocess.CompletedProcess(args, 1, '', "error: invalid option: '--nosave' and '--print' may not be used together")
        elif tool == 'pacman' and args[1] == '-Rs' and '--print' in args:
            names = [a for a in args[2:] if not a.startswith('-') and a != '%n']
            # -s takes dependencies nothing else needs, unless they were installed explicitly
            out = '\n'.join(names + [d for n in names for d in self.requires.get(n, []) if d in self.db and d not in self.explicit])
        elif tool == 'pacman' and args[1] == '-Rns':
            # -s also takes dependencies nothing else needs, unless they were installed explicitly
            names = {a for a in args[2:] if not a.startswith('-')}
            gone = names | {d for n in names for d in self.requires.get(n, []) if d not in self.explicit}
            needed = {d for o in self.db - gone for d in self.requires.get(o, [])}
            self.db -= gone - (needed - names)
        elif tool == 'pacman' and args[1] == '-Qdtq':
            needed = {d for n in self.db for d in self.requires.get(n, [])}
            out = '\n'.join(sorted(n for n in self.db if n in self.deps and n not in needed))
        elif tool == 'pacman' and args[1] == '-D':
            (self.explicit.update if args[2] == '--asexplicit' else self.explicit.difference_update)(args[3:])
        elif tool == 'pacman' and args[1] == '-Qeq':
            out = '\n'.join(sorted(self.explicit & self.db))
        elif tool == 'pacman' and args[1] == '-Qdq':
            out = '\n'.join(sorted(self.db - self.explicit))
        elif tool == 'pacman' and args[1] == '-Qlq':
            names = args[2:] or sorted(self.db)  # no names: every installed package
            out = '\n'.join(f for name in names for f in self.files.get(name, []))
        elif tool == 'semodule' and args[1] == '--list-modules=full':
            out = '\n'.join(f'{priority} {name:20} pp' for priority, name in sorted(self.modules))
        elif tool == 'semodule' and args[1] == '-X':
            self.modules.discard((args[2], args[4]))
        elif tool == 'systemctl' and args[1] == 'is-enabled':
            out = 'enabled' if args[-1] in self.enabled else 'disabled'
        elif tool == 'systemctl' and args[1] in ('enable', 'disable'):
            (self.enabled.add if args[1] == 'enable' else self.enabled.discard)(args[-1])
        elif tool == 'busctl' and args[1] == 'get-property':
            out = f's "{self.accounts.get(args[-1], "")}"'
        elif tool == 'busctl' and args[1] == 'call':
            self.accounts[{'SetSession': 'Session', 'SetXSession': 'XSession'}[args[5]]] = args[-1]
        if kw.get('check') and code:
            raise subprocess.CalledProcessError(code, args)
        return subprocess.CompletedProcess(args, code, out if kw.get('text') else out.encode(), '')


def host(family='arch', manager='none', **extra):
    return dict({'family': family, 'display_manager': manager, 'nix': {'kind': 'nix-installer'},
                 'selinux': False, 'userns_restricted': False}, **extra)


class SystemEngine(Root):
    def engine(self, fake, plan=None, **hostinfo):
        plan = dict({'user': 'tester', 'uid': 1000, 'desktop': 'default', 'apps': {}}, **(plan or {}))
        return system.System(plan, host(fake.family, **hostinfo), self.root, run=fake)

    def test_ini_round_trip_keeps_comments_and_other_keys(self):
        text = '# GDM\n[daemon]\nWaylandEnable=true\n\n[security]\n'
        new = system.ini_set(text, 'daemon', 'AutomaticLogin', 'tester')
        self.assertEqual(system.ini_get(new, 'daemon', 'AutomaticLogin'), 'tester')
        self.assertEqual(system.ini_set(new, 'daemon', 'AutomaticLogin', None), text)
        self.assertEqual(system.ini_set('', 'Last', 'Session', 'x'), '[Last]\nSession=x\n')

    def test_arch_lightdm_logs_in_only_members_of_autologin_and_the_uninstall_leaves_it(self):
        # Arch's /etc/pam.d/lightdm-autologin asks for the password unless the user is in the autologin group.
        fake = FakeHost('arch')
        self.put('etc/group', 'root:x:0:\nwheel:x:998:tester\n')
        engine = self.engine(fake, {'autologin': True}, manager='lightdm')
        engine.autologin('lightdm')
        self.assertIn(['groupadd', '--system', 'autologin'], fake.calls)
        self.assertIn(['gpasswd', '--add', 'tester', 'autologin'], fake.calls)
        fake.calls.clear()
        engine.uninstall()
        self.assertLess(fake.calls.index(['gpasswd', '--delete', 'tester', 'autologin']), fake.calls.index(['groupdel', 'autologin']))

    OMARCHY_GREETD = ('# The login screen and autologin, written by omarchy-system-login: run it\n'
                      '# again to change them rather than editing this file.\n\n[terminal]\nvt = 1\ntext_mode = false\n\n'
                      '[general]\nservice = "omarchy-login"\n\n[default_session]\n'
                      'command = "/usr/share/omarchy/default/splash/greeter tester"\nuser = "greeter"\n')

    def greetd(self, text, plan):
        fake = FakeHost('arch')
        self.put('etc/greetd/config.toml', text)
        self.put('usr/bin/agreety', '')
        engine = self.engine(fake, dict({'desktop': 'default'}, **plan), manager='greetd')
        engine.default_session()
        import tomllib
        return engine, tomllib.loads((self.root/'etc/greetd/config.toml').read_text())

    def test_greetd_on_omarchy_starts_quickintosh_at_boot_and_keeps_its_login_screen(self):
        # Omarchy signs the owner in at boot (the disk password is the sign-in); its login screen, after a sign-out,
        # always starts Omarchy: the fallback.
        text = self.OMARCHY_GREETD + '\n[initial_session]\ncommand = "/usr/share/omarchy/default/splash/login-session"\nuser = "tester"\n'
        engine, config = self.greetd(text, {})
        self.assertEqual(config['initial_session'], {'command': '/usr/local/bin/start-quickintosh', 'user': 'tester'})
        self.assertEqual(config['default_session']['command'], '/usr/share/omarchy/default/splash/greeter tester')
        self.assertEqual(config['general'], {'service': 'omarchy-login'})
        self.assertEqual(config['terminal'], {'vt': 1, 'text_mode': False})
        engine.uninstall()
        self.assertEqual((self.root/'etc/greetd/config.toml').read_text(), text)

    def test_greetd_with_a_password_login_on_omarchy_asks_for_it_and_starts_quickintosh(self):
        # No sign-in at boot: Omarchy's login screen would only ever start Omarchy, and the password stays asked.
        engine, config = self.greetd(self.OMARCHY_GREETD, {})
        self.assertNotIn('initial_session', config)
        self.assertEqual(config['default_session'], {'command': 'agreety --cmd /usr/local/bin/start-quickintosh', 'user': 'greeter'})
        engine.uninstall()
        self.assertEqual((self.root/'etc/greetd/config.toml').read_text(), self.OMARCHY_GREETD)

    def test_greetd_autologin_when_asked_and_a_greeter_that_takes_a_command_gets_ours(self):
        text = '[terminal]\nvt = 1\n\n[default_session]\ncommand = "tuigreet --time --cmd \'uwsm start hyprland.desktop\'"\nuser = "greeter"\n'
        engine, config = self.greetd(text, {'autologin': True})
        self.assertEqual(config['initial_session'], {'command': '/usr/local/bin/start-quickintosh', 'user': 'tester'})
        self.assertEqual(config['default_session']['command'], 'tuigreet --time --cmd /usr/local/bin/start-quickintosh')
        engine.uninstall()
        self.assertEqual((self.root/'etc/greetd/config.toml').read_text(), text)

    def test_an_autologin_group_the_person_already_uses_stays(self):
        for family, group in (('arch', 'autologin:x:900:tester\n'), ('debian', ''), ('fedora', '')):
            fake = FakeHost(family)
            self.put('etc/group', 'root:x:0:\n' + group)
            engine = self.engine(fake, {'autologin': True}, manager='lightdm')
            engine.autologin('lightdm')
            engine.uninstall()
            self.assertFalse([c for c in fake.calls if c[0] in ('groupadd', 'gpasswd', 'groupdel')], family)

    def test_two_installs_each_clean_up_their_own_leftovers(self):
        # Replace adds a second install (LightDM) to the receipt; the uninstall of each judges its own files.
        fake = FakeHost('arch', installed={'base'})
        fake.files = {'foo': ['/etc/foo/', '/etc/foo/foo.conf'],
                      'lightdm': ['/etc/lightdm/', '/etc/lightdm/lightdm.conf', '/usr/lib/tmpfiles.d/lightdm.conf']}
        self.put('etc/passwd', 'root:x:0:0::/root:/bin/bash\ntester:x:1000:1000::/home/tester:/bin/bash\n')
        self.put('usr/share/icons/breeze/index.theme', '[Icon Theme]\n')
        engine = self.engine(fake)
        engine.recorded_install(['foo'])
        self.put('etc/foo/foo.conf', 'x')
        engine.recorded_install(['lightdm'], upgrade=False)
        self.put('etc/lightdm/lightdm.conf', '[Seat:*]\n')
        self.put('usr/lib/tmpfiles.d/lightdm.conf', 'd /run/lightdm 0711 lightdm lightdm -\nd /var/lib/lightdm-data 1770 lightdm lightdm -\n')
        self.put('var/lib/lightdm-data/lightdm/.local/state/x', 'greeter state')  # made by systemd-tmpfiles and the greeter
        self.put('usr/share/icons/breeze/icon-theme.cache', 'cache')  # GTK's hook ran while LightDM's GTK was there
        engine.uninstall()
        self.assertFalse((self.root/'etc/foo').exists())
        self.assertFalse((self.root/'etc/lightdm').exists())
        self.assertFalse((self.root/'var/lib/lightdm-data').exists())
        self.assertFalse((self.root/'usr/share/icons/breeze/icon-theme.cache').exists())
        self.assertTrue((self.root/'usr/share/icons/breeze/index.theme').exists())

    def test_fedora_reasons_are_read_and_set_without_a_question(self):
        # dnf mark asks "Is this ok [y/N]" and aborts without an answer; weak dependencies are their own reason.
        calls = []

        def run(args, **kw):
            calls.append(list(args))
            out = 'mutter\tDependency\npipewire-pulseaudio\tWeak Dependency\ngnome-shell\tGroup\nvim\tUser\n'
            return subprocess.CompletedProcess(args, 0, out if args[:2] == ['dnf', 'repoquery'] else '', '')
        packages = system.Packages('fedora', run)
        self.assertEqual(packages.reasons(), {'mutter': 'dependency', 'pipewire-pulseaudio': 'weak', 'gnome-shell': 'group',
                                              'vim': 'user'})
        self.assertEqual(packages.explicit(), {'vim'})
        calls.clear()
        packages.set_reasons({'mutter': 'dependency', 'pipewire-pulseaudio': 'weak', 'gnome-shell': 'group'})
        self.assertEqual(calls, [['dnf', 'mark', '-y', 'dependency', 'mutter'], ['dnf', 'mark', '-y', 'weak', 'pipewire-pulseaudio']])

    def test_fedora_group_reasons_come_back_with_their_group(self):
        # dnf keeps a removed package in its group's list (groups.toml); a reinstall marks it User until
        # "dnf mark group" gives it back to the group, as it was on a Fedora edition installed from its image.
        calls = []
        self.put('usr/lib/sysimage/libdnf5/groups.toml', 'version = "1.0"\n\n[groups]\n[groups.core]\npackages = ["sudo"]\n'
                 'userinstalled = false\n\n[groups.kde-desktop]\npackage_types = ["mandatory"]\n'
                 'packages = [\n    "plasma-desktop",\n    "dolphin",\n]\nuserinstalled = true\n')

        def run(args, **kw):
            calls.append(list(args))
            out = 'plasma-desktop\tGroup\ndolphin\tGroup\nsudo\tGroup\nkwin\tGroup\nvim\tUser\n'
            return subprocess.CompletedProcess(args, 0, out if args[:2] == ['dnf', 'repoquery'] else '', '')
        packages = system.Packages('fedora', run, root=self.root)
        reasons = packages.reasons()
        self.assertEqual(reasons, {'plasma-desktop': 'group:kde-desktop', 'dolphin': 'group:kde-desktop', 'sudo': 'group:core',
                                   'kwin': 'group', 'vim': 'user'})
        self.assertEqual(packages.explicit(), {'vim'})
        calls.clear()
        packages.set_reasons({n: reasons[n] for n in ('plasma-desktop', 'dolphin', 'kwin')})
        self.assertEqual(calls, [['dnf', 'mark', '-y', 'group', 'kde-desktop', 'dolphin', 'plasma-desktop']])

    def test_names_per_family_and_options(self):
        self.assertIn('libpam-gnome-keyring', system.package_names('debian', system.CORE))
        # Xwayland dlopens libEGL.so.1 and aborts when it is missing (seen on Ubuntu 24.04 server).
        self.assertTrue({'xwayland', 'libegl1', 'libegl-mesa0'} <= set(system.package_names('debian', system.CORE)))
        self.assertIn('pipewire-pulseaudio', system.package_names('fedora', system.CORE))
        self.assertNotIn('kdeconnect', system.package_names('arch', system.wanted_groups({'apps': {}}, host())))
        groups = system.wanted_groups({'apps': {'kdeconnect': True, 'bluetooth': False, 'spotify': False}}, host())
        self.assertIn('kdeconnect', groups)
        self.assertIn('flatpak', groups)  # the App Store needs it without Spotify
        self.assertNotIn('bluetooth', groups)
        self.assertIn('selinux', system.wanted_groups({}, host('fedora', selinux=True)))

    def test_only_packages_we_added_are_removed_and_needed_ones_stay(self):
        fake = FakeHost(installed={'base', 'python'}, requires={'pipewire-pulse': ['libpulse'], 'gnome-keyring': ['gcr']})
        engine = self.engine(fake)
        engine.install_packages()
        added = [e for e in engine.receipt.data['entries'] if e['kind'] == 'packages'][0]['added']
        self.assertIn('libpulse', added)
        self.assertNotIn('python', added)  # was there before
        fake.db.add('user-app')
        fake.requires['user-app'] = ['gcr']  # the user installed something that needs one of ours
        notes = engine.uninstall()
        self.assertEqual(fake.db, {'base', 'python', 'user-app', 'gcr'})
        self.assertIn('gcr', notes[0])

    def test_service_returns_to_previous_state(self):
        fake = FakeHost()
        fake.enabled.add('nix-daemon.socket')
        engine = self.engine(fake)
        engine.enable('bluetooth.service')
        engine.enable('nix-daemon.socket')  # already on: not recorded
        engine.uninstall()
        self.assertEqual(fake.enabled, {'nix-daemon.socket'})

    def test_gdm_default_session_and_autologin_revert(self):
        fake = FakeHost()
        fake.accounts['Session'] = 'gnome'
        self.put('etc/gdm/custom.conf', '[daemon]\n# keep me\n')
        engine = self.engine(fake, {'autologin': True}, manager='gdm')
        engine.default_session()
        self.assertEqual(fake.accounts['Session'], 'quickintosh')
        conf = (self.root/'etc/gdm/custom.conf').read_text()
        self.assertIn('AutomaticLogin=tester', conf)
        self.assertEqual(engine.uninstall(), [])
        self.assertEqual(fake.accounts, {'Session': 'gnome', 'XSession': ''})
        self.assertEqual((self.root/'etc/gdm/custom.conf').read_text(), '[daemon]\n# keep me\n')

    def test_first_login_records_go_when_the_first_login_was_ours(self):
        # Mint 27: nobody had logged in on screen before; the Quickintosh login made these, the uninstall takes them.
        fake = FakeHost()
        engine = self.engine(fake, {'autologin': True}, manager='lightdm')
        engine.default_session()
        self.put('var/lib/AccountsService/users/tester', '[User]\nSession=quickintosh\n')
        (self.root/'var/lib/lightdm-data/tester').mkdir(parents=True)
        engine.uninstall()
        self.assertFalse((self.root/'var/lib/AccountsService/users/tester').exists())
        self.assertFalse((self.root/'var/lib/lightdm-data/tester').exists())

    def test_login_records_that_were_there_stay(self):
        fake = FakeHost()
        self.put('var/lib/AccountsService/users/tester', '[User]\nIcon=/home/tester/.face\n')
        self.put('var/lib/lightdm-data/tester/greeter.conf', 'x')
        engine = self.engine(fake, {'autologin': True}, manager='lightdm')
        engine.default_session()
        engine.uninstall()
        self.assertTrue((self.root/'var/lib/AccountsService/users/tester').exists())
        self.assertTrue((self.root/'var/lib/lightdm-data/tester/greeter.conf').exists())

    def test_a_first_login_folder_with_files_in_it_stays(self):
        fake = FakeHost()
        engine = self.engine(fake, {}, manager='lightdm')
        engine.default_session()
        self.put('var/lib/lightdm-data/tester/kept', 'someone put this here')
        engine.uninstall()
        self.assertTrue((self.root/'var/lib/lightdm-data/tester/kept').exists())

    def test_add_mode_changes_no_login_setting(self):
        fake = FakeHost()
        self.engine(fake, {'desktop': 'add'}, manager='sddm').default_session()
        self.assertFalse((self.root/'var/lib/sddm').exists())

    def test_sddm_state_and_drop_in(self):
        fake = FakeHost()
        self.put('var/lib/sddm/state.conf', '[Last]\nSession=/usr/share/wayland-sessions/plasma.desktop\nUser=tester\n')
        engine = self.engine(fake, {'autologin': True}, manager='sddm')
        engine.default_session()
        self.assertIn('quickintosh.desktop', (self.root/'var/lib/sddm/state.conf').read_text())
        self.assertTrue((self.root/'etc/sddm.conf.d/90-quickintosh.conf').is_file())
        engine.uninstall()
        self.assertIn('plasma.desktop', (self.root/'var/lib/sddm/state.conf').read_text())
        self.assertFalse((self.root/'etc/sddm.conf.d').exists())

    def test_text_login_gets_autostart_block_only(self):
        fake = FakeHost()
        self.put('home/tester/.bash_profile', '[[ -f ~/.bashrc ]] && . ~/.bashrc\n')
        engine = self.engine(fake, manager='none')
        engine.default_session()
        self.assertIn('exec /usr/local/bin/start-quickintosh', (self.root/'home/tester/.bash_profile').read_text())
        engine.uninstall()
        self.assertEqual((self.root/'home/tester/.bash_profile').read_text(), '[[ -f ~/.bashrc ]] && . ~/.bashrc\n')

    def test_text_login_takes_tty1_back_from_kmscon_and_gives_it_back(self):
        # Fedora 45 draws consoles with kmscon: its logins run on a pseudo-terminal, where no compositor starts.
        fake = FakeHost('fedora')
        fake.enabled = {'kmsconvt@tty1.service'}
        self.put('etc/systemd/system/getty.target.wants/kmsconvt@tty1.service', '')
        self.put('home/tester/.bash_profile', '# .bash_profile\n')
        engine = self.engine(fake, manager='none')
        engine.default_session()
        self.assertEqual(fake.enabled, {'getty@tty1.service'})
        engine.uninstall()
        self.assertNotIn('getty@tty1.service', fake.enabled)  # kmscon's links: test_console_links_come_back_exactly
        # The console may be running the uninstall: nothing on it is stopped now, the restart switches it.
        self.assertIn(['systemctl', 'disable', 'getty@tty1.service'], fake.calls)
        self.assertNotIn(['systemctl', 'disable', '--now', 'getty@tty1.service'], fake.calls)

    def test_console_links_come_back_exactly_without_aliases_the_system_never_had(self):
        # systemctl enable getty@tty1 adds an autovt@tty1 alias that disable keeps; enabling kmscon again would
        # add its own. The undo restores the links as they were.
        fake = FakeHost('fedora')
        fake.enabled = {'kmsconvt@tty1.service'}
        system_dir = self.root/'etc/systemd/system'
        self.put('etc/systemd/system/.keep', '')
        (system_dir/'getty.target.wants').mkdir(parents=True, exist_ok=True)
        (system_dir/'getty.target.wants/kmsconvt@tty1.service').symlink_to('/usr/lib/systemd/system/kmsconvt@.service')
        real = fake.__call__
        def systemctl(args, **kw):
            if args[:2] == ['systemctl', 'enable'] and args[-1] == 'getty@tty1.service':
                (system_dir/'getty.target.wants/getty@tty1.service').symlink_to('/usr/lib/systemd/system/getty@.service')
                (system_dir/'autovt@tty1.service').symlink_to('/usr/lib/systemd/system/getty@.service')
            if args[:2] == ['systemctl', 'disable'] and args[-1] == 'kmsconvt@tty1.service':
                (system_dir/'getty.target.wants/kmsconvt@tty1.service').unlink()
            if args[:2] == ['systemctl', 'disable'] and args[-1] == 'getty@tty1.service':
                (system_dir/'getty.target.wants/getty@tty1.service').unlink()  # the alias stays, as on Fedora
            return real(args, **kw)
        self.put('home/tester/.bash_profile', '')
        engine = SystemEngine.engine(self, fake, manager='none')
        engine.run = systemctl
        engine.receipt.run = systemctl
        engine.default_session()
        engine.uninstall()
        links = sorted(str(p.relative_to(system_dir)) for p in system_dir.rglob('*') if p.is_symlink())
        self.assertEqual(links, ['getty.target.wants/kmsconvt@tty1.service'])
        self.assertEqual(os.readlink(system_dir/'getty.target.wants/kmsconvt@tty1.service'),
                         '/usr/lib/systemd/system/kmsconvt@.service')

    def test_text_login_leaves_a_classic_console_alone(self):
        fake = FakeHost()
        fake.enabled = {'getty@tty1.service'}
        self.put('home/tester/.bash_profile', '')
        engine = self.engine(fake, manager='none')
        engine.default_session()
        engine.uninstall()
        self.assertEqual(fake.enabled, {'getty@tty1.service'})
        self.assertFalse([c for c in fake.calls if c[:2] in (['systemctl', 'enable'], ['systemctl', 'disable'])])

    def test_a_dead_third_party_repository_does_not_stop_the_install(self):
        calls = []
        def run(args, **kw):
            calls.append(list(args))
            code = 100 if args[:2] == ['apt-get', 'update'] else 0  # one PPA answers 404
            if kw.get('check') and code:
                raise subprocess.CalledProcessError(code, args)
            return subprocess.CompletedProcess(args, code, '', '')
        system.Packages('debian', run).install(['xwayland'])
        self.assertEqual(calls[-1][:2], ['apt-get', 'install'])
        calls.clear()
        system.Packages('fedora', run).install(['xorg-x11-server-Xwayland'])
        self.assertIn('--setopt=skip_if_unavailable=True', calls[-1])

    def test_apparmor_only_when_restricted(self):
        fake = FakeHost('debian')
        self.engine(fake).apparmor()
        self.assertFalse((self.root/'etc/apparmor.d').exists())
        engine = self.engine(fake, userns_restricted=True)
        engine.apparmor()
        self.assertIn('userns,', (self.root/'etc/apparmor.d/quickintosh-nix').read_text())
        engine.uninstall()
        self.assertIn(['apparmor_parser', '-R', '/etc/apparmor.d/quickintosh-nix'], fake.calls)
        self.assertFalse((self.root/'etc/apparmor.d').exists())

    def test_cache_config_reverts_to_admin_file(self):
        fake = FakeHost()
        self.put('etc/nix/nix.conf', 'build-users-group = nixbld\n')
        engine = self.engine(fake)
        engine.binary_cache('https://quickintosh.cachix.org', 'k')
        engine.register_session({'quickintosh-lock': 'auth include quickintosh-system-auth\n'})
        engine.uninstall()
        self.assertEqual((self.root/'etc/nix/nix.conf').read_text(), 'build-users-group = nixbld\n')
        self.assertEqual(sorted(p.name for p in self.root.rglob('*') if p.is_file()), ['nix.conf'])



import importlib  # noqa: E402
import time as _time  # noqa: E402


class HomePurge(Root):
    def setUp(self):
        super().setUp()
        self.home = self.root/'home'
        self.home.mkdir()
        patcher = unittest.mock.patch.dict(os.environ, {'HOME': str(self.home), 'PATH': '/nonexistent'})
        patcher.start()
        self.addCleanup(patcher.stop)
        import home
        self.mod = importlib.reload(home)

    def write(self, relative, text='x', age=0):
        path = self.home/relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        if age:
            os.utime(path, (_time.time()-age, _time.time()-age))
        return path

    def test_keeps_user_data_and_removes_only_ours(self):
        self.write('.bashrc')
        self.write('.config/nvim/init.lua')
        self.mod.before()
        # The install: Quickintosh files, xdg folders, a shared parent that did not exist.
        self.write('.config/quickintosh/hypr/hyprland.lua', age=100)
        self.write('.local/share/quickintosh/builds/install.log', age=100)
        self.write('.local/bin/start-quickintosh', age=100)
        (self.home/'Documents').mkdir()
        self.write('.config/user-dirs.dirs', age=100)
        self.mod.after()
        # Later: the user saves a document and installs an app; the desktop writes its cache.
        self.write('Documents/thesis.odt')
        self.write('.local/share/zed/db.sqlite')
        self.write('.cache/quickshell/qmlcache/a', age=0)
        self.assertEqual(self.mod.purge(str(self.root/'nosetup')), 0)
        left = sorted(str(p.relative_to(self.home)) for p in self.home.rglob('*') if p.is_file())
        self.assertEqual(left, sorted(['.bashrc', '.config/nvim/init.lua', 'Documents/thesis.odt', '.local/share/zed/db.sqlite']))
        self.assertFalse((self.home/'.local/bin').exists())
        self.assertFalse((self.home/'.cache').exists())

    def test_fresh_home_returns_to_empty(self):
        self.mod.before()
        self.write('.config/quickintosh/a', age=100)
        (self.home/'Desktop').mkdir()
        self.write('.config/systemd/user/quickintosh-portal-hyprland.service', age=100)
        self.mod.after()
        self.mod.purge(str(self.root/'nosetup'))
        self.assertEqual(list(self.home.iterdir()), [])

    def test_only_the_desktops_own_leftover_processes_and_services_are_stopped(self):
        bundle = '/nix/store/'+'b'*32+'-quickintosh-arch-bundle'
        python = '/nix/store/'+'p'*32+'-python3-3.14.7'
        paths = {bundle, python}
        processes = {
            10: (python+'/bin/python3.14', 'PATH='+bundle+'/runtime/bin:/usr/bin\0spotify_setup.py'),  # background setup
            11: (bundle+'/runtime/bin/gdbus', 'monitor'),                                              # helper
            12: (python+'/bin/python3.14', 'PATH=/home/u/.nix-profile/bin\0myscript.py'),             # person's own
            13: ('/usr/bin/bash', 'PATH='+bundle+'/runtime/bin'),                                       # a terminal
            14: (python+'/bin/python3.14', bundle+' purge'),                                            # this uninstall
        }
        self.assertEqual(self.mod.strays(paths, bundle, processes, protected={14}), [10, 11])
        shown = ['Id=quickintosh-discord-watch.service\nFragmentPath=/home/u/.config/systemd/user/x\nExecStart=',
                 'Id=pipewire.service\nFragmentPath=/usr/lib/systemd/user/pipewire.service\nExecStart={ path=/usr/bin/pipewire }',
                 'Id=app-portal.service\nExecStart={ path='+bundle+'/runtime/bin/xdg-desktop-portal-hyprland }']
        self.assertEqual(self.mod.desktop_units(shown, bundle), ['quickintosh-discord-watch.service', 'app-portal.service'])

    def test_folders_the_installer_and_nix_made_before_the_picture_are_not_the_persons(self):
        # The installer lists the home folder first; then it makes its builds folder and installs Nix.
        self.write('.bashrc', 'mine')
        self.write('.config/app/settings', 'mine')
        listing = self.root/'early'
        listing.write_text('.bashrc\n.config\n.config/app\n')
        self.write('.local/share/quickintosh/builds/install.lock')
        self.write('.local/state/nix/profiles/profile')
        self.write('.nix-profile/bin/x')
        with unittest.mock.patch.dict(os.environ, {'QUICKINTOSH_EARLY': str(listing)}):
            self.mod.before()
        self.mod.after()
        self.mod.purge(str(self.root/'nosetup'))
        self.assertEqual(sorted(p.name for p in self.home.iterdir()), ['.bashrc', '.config'])
        self.assertEqual(self.mod.made_by_install('.local/share/quickintosh', {'.local'}), True)
        self.assertEqual(self.mod.made_by_install('.config/app/deep', {'.config', '.config/app'}), False)

    def test_the_installer_lists_the_same_folders_the_engine_reads(self):
        script = (Path(__file__).resolve().parents[1]/'installer/install.sh.in').read_text()
        listed = re.search(r"for folder in (.*); do\n\s+\[\[ -d \$HOME/\$folder", script).group(1).split()
        self.assertEqual(tuple('' if f == "''" else f for f in listed), self.mod.EARLY_SCOPE)

    def test_an_earlier_nix_stays_and_quickintosh_folders_go_even_from_an_old_picture(self):
        self.write('.nix-profile/bin/mine')
        self.write('.local/share/quickintosh/builds/old.log')  # from an older installer, in the picture
        self.mod.before()
        self.mod.after()
        self.mod.purge(str(self.root/'nosetup'))
        self.assertTrue((self.home/'.nix-profile/bin/mine').exists())
        self.assertFalse((self.home/'.local/share/quickintosh').exists())

    def test_traces_of_the_running_desktop_go_and_the_persons_files_stay(self):
        self.mod.before()
        self.write('.config/quickintosh/a', age=100)
        self.mod.after()
        # The session, after the install: XDG folders, settings stores, caches, theme links, app state.
        for folder in ('Desktop', 'Documents', 'Music', 'Pictures/Screenshots'):
            (self.home/folder).mkdir(parents=True)
        for relative in ('.config/user-dirs.dirs', '.config/dconf/user', '.config/pulse/cookie', '.cache/fontconfig/x.cache-9',
                         '.local/share/hyprland/lastVersion', '.local/share/nautilus/tags/meta.db', '.local/state/wireplumber/x',
                         '.config/glib-2.0/settings/keyfile', '.xsession-errors'):  # LightDM's session log
            self.write(relative)
        (self.home/'.local/share/themes').mkdir(parents=True)
        (self.home/'.local/share/themes/MacTahoe-Dark').symlink_to('/nix/store/'+'a'*32+'-tahoe/share/themes/MacTahoe-Dark')
        self.write('.local/share/dbus-1/services/org.gnome.Nautilus.service', 'Exec=/nix/store/abc-finder/bin/nautilus')
        (self.home/'.steam/steam/steamui/skins').mkdir(parents=True)  # theme output removed by the profile, folders left
        (self.home/'.local/share/keyrings').mkdir(parents=True)
        # The person's own things, also created after the install.
        self.write('Documents/thesis.odt')
        self.write('.config/someapp/settings.json')
        self.write('.local/share/keyrings/login.keyring')
        self.write('.local/share/applications/my-script.desktop', 'Exec=/usr/bin/mine')
        self.mod.purge(str(self.root/'nosetup'))
        left = sorted(str(p.relative_to(self.home)) for p in self.home.rglob('*') if not p.is_dir() or p.is_symlink())
        self.assertEqual(left, ['.config/someapp/settings.json', '.local/share/applications/my-script.desktop',
                                '.local/share/keyrings/login.keyring', 'Documents/thesis.odt'])
        self.assertEqual(sorted(p.name for p in self.home.iterdir()), ['.config', '.local', 'Documents'])

    def test_the_screenshots_folder_goes_from_a_pictures_folder_that_was_there(self):
        # A desktop being replaced made ~/Pictures; Quickintosh's first start makes Screenshots inside it.
        (self.home/'Pictures').mkdir(parents=True)
        self.write('Pictures/holiday.jpg', age=100)
        self.mod.before()
        self.mod.after()
        (self.home/'Pictures/Screenshots').mkdir()
        self.mod.purge(str(self.root/'nosetup'))
        self.assertEqual(sorted(p.name for p in (self.home/'Pictures').iterdir()), ['holiday.jpg'])

    def test_screenshots_the_person_took_stay(self):
        (self.home/'Pictures').mkdir(parents=True)
        self.mod.before()
        self.mod.after()
        self.write('Pictures/Screenshots/Screenshot 1.png')
        self.mod.purge(str(self.root/'nosetup'))
        self.assertTrue((self.home/'Pictures/Screenshots/Screenshot 1.png').exists())

    def test_asking_flatpak_leaves_no_repository_in_a_flatpak_folder_that_was_there(self):
        # GNOME made ~/.local/share/flatpak (only db/); any --user question turns it into a repository.
        tools = self.root/'tools'
        tools.mkdir()
        (tools/'flatpak').write_text('#!/bin/sh\ncase "$*" in *--user*) /usr/bin/mkdir -p "$HOME/.local/share/flatpak/repo/objects" '
                                     '"$HOME/.local/share/flatpak/exports/share"; /usr/bin/touch "$HOME/.local/share/flatpak/.changed";; esac\n')
        (tools/'flatpak').chmod(0o755)
        (tools/'env').symlink_to('/usr/bin/env')
        (tools/'sudo').write_text('#!/bin/sh\nexit 0\n')
        (tools/'sudo').chmod(0o755)
        (self.home/'.local/share/flatpak/db').mkdir(parents=True)
        with unittest.mock.patch.dict(os.environ, {'PATH': str(tools)}):
            self.mod.before()
            self.mod.after()
            self.mod.purge(str(self.root/'nosetup'))
        self.assertEqual(sorted(p.name for p in (self.home/'.local/share/flatpak').iterdir()), ['db'])

    def test_a_picture_from_an_older_release_judges_only_the_folders_it_listed(self):
        # Releases before 2026-12-22 did not list Pictures or the Flatpak folder: what is in them stays.
        (self.home/'.local/share/flatpak/db').mkdir(parents=True)
        (self.home/'Pictures/Trips').mkdir(parents=True)
        self.mod.before()
        first = json.loads((self.mod.STATE/'before.json').read_text())
        first['entries'] = [e for e in first['entries'] if not e.startswith(('Pictures/', '.local/share/flatpak/'))]
        del first['watched']
        (self.mod.STATE/'before.json').write_text(json.dumps(first))
        self.mod.after()
        self.mod.purge(str(self.root/'nosetup'))
        self.assertTrue((self.home/'.local/share/flatpak/db').is_dir())
        self.assertTrue((self.home/'Pictures/Trips').is_dir())

    def test_an_older_picture_still_cleans_a_nautilus_folder_the_desktop_made(self):
        self.mod.before()
        first = json.loads((self.mod.STATE/'before.json').read_text())
        del first['watched']
        (self.mod.STATE/'before.json').write_text(json.dumps(first))
        self.mod.after()
        self.write('.local/share/nautilus/tags/meta.db', 'Finder')
        self.write('.local/share/nautilus/scripts/Send to Dynamic Island', '# Quickintosh managed file tray service\n')
        self.mod.purge(str(self.root/'nosetup'))
        self.assertFalse((self.home/'.local/share/nautilus').exists())

    def test_finder_actions_go_from_a_nautilus_folder_that_was_there(self):
        # Ubuntu GNOME: ~/.local/share/nautilus existed, so the Finder actions written inside it were never looked at.
        self.write('.local/share/nautilus/tags/meta.db', 'GNOME', age=100)
        self.write('.local/share/nautilus/scripts/Mine before', '#!/bin/sh\necho mine\n', age=100)
        self.mod.before()
        marker = '#!/bin/sh\n# Quickintosh managed file tray service\nexec /nix/store/x-python bridge "$@"\n'
        self.write('.local/share/nautilus/scripts/Send to Dynamic Island', marker)
        self.mod.after()
        self.write('.local/share/nautilus/scripts/Mine after', '#!/bin/sh\necho mine too\n')
        self.mod.purge(str(self.root/'nosetup'))
        scripts = self.home/'.local/share/nautilus/scripts'
        self.assertEqual(sorted(p.name for p in scripts.iterdir()), ['Mine after', 'Mine before'])
        self.assertTrue((self.home/'.local/share/nautilus/tags/meta.db').exists())

    def test_a_session_log_from_before_the_install_stays(self):
        self.write('.xsession-errors', 'Cinnamon session log', age=100)
        self.mod.before()
        self.mod.after()
        self.write('.xsession-errors', 'Quickintosh session log')  # every login rewrites it
        self.mod.purge(str(self.root/'nosetup'))
        self.assertTrue((self.home/'.xsession-errors').exists())

    def test_half_finished_install_and_a_flatpak_that_creates_folders(self):
        tools = self.root/'tools'
        tools.mkdir()
        # Like the real one: any --user question creates ~/.local/share/flatpak and a cache folder.
        (tools/'flatpak').write_text('#!/bin/sh\ncase "$*" in *--user*) mkdir -p "$HOME/.local/share/flatpak/repo" '
                                     '"${XDG_CACHE_HOME:-$HOME/.cache}/flatpak";; esac\n')
        (tools/'flatpak').chmod(0o755)
        (tools/'env').symlink_to('/usr/bin/env')
        with unittest.mock.patch.dict(os.environ, {'PATH': str(tools)}):
            self.mod.before()
            self.assertFalse((self.home/'.local/share').exists())
            self.assertFalse((self.home/'.cache').exists())
            self.write('.config/quickintosh/a', age=100)
            self.write('.cache/nix/fetcher-cache-v4.sqlite', age=100)
            # no after(): the install failed at the last step
            self.mod.purge(str(self.root/'nosetup'))
        self.assertEqual(list(self.home.iterdir()), [])



class Leftovers(Root):
    def test_state_left_by_removed_packages_goes_admin_state_stays(self):
        fake = FakeHost(installed={'base'})
        fake.files = {'bluez': ['/etc/bluetooth/', '/etc/bluetooth/main.conf', '/usr/bin/bluetoothd']}
        self.put('etc/hostname', 'vm')
        self.put('var/lib/docker/x')  # existed before: never touched
        engine = SystemEngine.engine(self, fake, {'apps': {'spotify': True}})
        engine.packages.install = lambda names, upgrade=True, log=None, **kw: fake.db.update({'bluez', 'flatpak'})
        engine.install_packages()
        self.put('etc/bluetooth/main.conf.pacsave')   # left by pacman after removal
        self.put('var/lib/flatpak/repo/config')       # created by the package, not in its file list
        self.put('var/lib/libvirt/x')                 # the user installed something else later
        engine.uninstall()
        self.assertFalse((self.root/'etc/bluetooth').exists())
        self.assertFalse((self.root/'var/lib/flatpak').exists())
        for kept in ('etc/hostname', 'var/lib/docker/x', 'var/lib/libvirt/x'):
            self.assertTrue((self.root/kept).exists(), kept)



import py_compile  # noqa: E402
import apply  # noqa: E402
import i18n  # noqa: E402


class Front(unittest.TestCase):
    def test_every_engine_file_compiles(self):
        for path in (Path(__file__).resolve().parents[1]/'installer/engine').glob('*.py'):
            compile(path.read_text(), str(path), 'exec')

    def test_every_string_in_three_languages(self):
        for key, values in i18n.STRINGS.items():
            self.assertEqual(len(values), 3, key)
            self.assertTrue(all(values), key)
        self.assertIn('function tr', i18n.javascript())

    def test_summary_lists_every_change(self):
        host = {'name': 'Ubuntu 24.04', 'display_manager': 'gdm3', 'userns_restricted': True, 'desktops': {}}
        plan = apply.default_plan(host, 'tester', 'pt')
        plan.update(desktop='replace', remove=['gnome'], autologin=True)
        text = '\n'.join(apply.summary(plan, i18n.text('pt')))
        for part in ('Ubuntu 24.04', 'GDM', 'Remover GNOME', 'AppArmor', 'Spotify', '--uninstall', 'automaticamente'):
            self.assertIn(part, text)
        self.assertIn('Trocar a tela de login GDM pela LightDM', text)
        self.assertNotIn('padrão em', text)
        plan.update(remove=['xfce'])  # GDM stays when only Xfce goes
        text = '\n'.join(apply.summary(plan, i18n.text('en')))
        self.assertIn('default in: GDM', text)
        self.assertNotIn('LightDM', text)

    def test_on_omarchy_the_summary_says_it_stays_and_why(self):
        host = {'name': 'Omarchy', 'display_manager': 'greetd', 'desktops': {'omarchy': ['/usr/share/omarchy']}, 'omarchy': True}
        plan = apply.default_plan(host, 'tester', 'en')
        text = '\n'.join(apply.summary(plan, i18n.text('en')))
        self.assertIn('Omarchy is the operating system here', text)
        self.assertIn('omarchy_stays', i18n.STRINGS)
        plan['desktop'] = 'add'  # beside it, nothing to explain
        self.assertNotIn('operating system', '\n'.join(apply.summary(plan, i18n.text('en'))))
        shell = (Path(__file__).parent.parent/'installer/wizard/shell.qml').read_text()
        self.assertIn('tr("omarchy_stays")', shell)  # the window's summary says it too



class NixRemoval(Root):
    def test_shared_folders_come_back_after_nix_uninstall(self):
        fake = FakeHost()
        self.put('nix/nix-installer', '', 0o755)
        engine = SystemEngine.engine(self, fake)
        self.put('root/.cache/nix/binary-cache-v8.sqlite')
        self.put('root/.cache/fontconfig/x')  # someone else's cache under a parent we did not create
        self.put('root/.nix-defexpr/channels')
        engine.receipt.record(kind='nix-installer', dirs=['/etc/tmpfiles.d'], root_existing=['/root/.cache'])
        engine.uninstall()
        self.assertFalse((self.root/'root/.cache/nix').exists())
        self.assertFalse((self.root/'root/.nix-defexpr').exists())
        self.assertTrue((self.root/'root/.cache/fontconfig/x').exists())
        self.assertIn([str(self.root/'nix/nix-installer'), 'uninstall', '--no-confirm'], fake.calls)
        self.assertTrue((self.root/'etc/tmpfiles.d').is_dir())



import desktops  # noqa: E402


class DesktopRemoval(Root):
    def gnome_host(self):
        fake = FakeHost(installed={'base', 'linux', 'networkmanager', 'nautilus', 'gnome-shell', 'gdm', 'mutter', 'gjs', 'vim'},
                        requires={'gnome-shell': ['mutter', 'gjs'], 'gdm': ['gnome-shell']})
        fake.groups = {'gnome': ['gnome-shell', 'nautilus', 'gdm', 'gnome-calendar']}
        fake.deps = {'mutter', 'gjs'}
        self.put('etc/passwd', 'root:x:0:0::/root:/bin/bash\ntester:x:1000:1000::/home/tester:/bin/bash\n')
        self.put('home/tester/.config/nautilus/state', 'x')
        self.put('home/tester/.local/share/gnome-shell/extensions/e/metadata.json', '{}')
        self.put('home/tester/.config/dconf/user', 'shared')  # every GTK app: never removed
        self.put('home/tester/.config/monitors.xml', '<monitors/>')
        engine = SystemEngine.engine(self, fake, {'desktop': 'replace', 'remove': ['gnome']}, manager='gdm',
                                     desktops={'gnome': ['/usr/share/wayland-sessions/gnome.desktop']})
        engine.packages.install = lambda names, upgrade=True, log=None, **kw: fake.db.update(names)
        return fake, engine

    def test_gnome_removed_with_login_manager_switch_and_fully_restored(self):
        fake, engine = self.gnome_host()
        self.assertEqual(desktops.remove(engine), ['gnome'])
        self.assertFalse({'gnome-shell', 'gdm', 'nautilus', 'mutter', 'gjs'} & fake.db)
        self.assertTrue({'lightdm', 'lightdm-gtk-greeter', 'networkmanager', 'linux', 'vim'} <= fake.db)
        self.assertIn('lightdm.service', fake.enabled)
        self.assertIn('networkmanager', fake.explicit)  # pinned before anything was removed
        self.assertFalse((self.root/'home/tester/.config/nautilus').exists())
        self.assertFalse((self.root/'home/tester/.local/share/gnome-shell').exists())
        self.assertTrue((self.root/'home/tester/.config/dconf/user').exists())
        self.assertEqual(engine.uninstall(), [])
        self.assertTrue({'gnome-shell', 'gdm', 'nautilus', 'mutter', 'gjs'} <= fake.db)
        self.assertNotIn('lightdm', fake.db)
        self.assertIn('gdm.service', fake.enabled)
        self.assertNotIn('lightdm.service', fake.enabled)
        self.assertEqual((self.root/'home/tester/.config/monitors.xml').read_text(), '<monitors/>')
        self.assertTrue((self.root/'home/tester/.local/share/gnome-shell/extensions/e/metadata.json').exists())

    def test_install_reasons_are_exactly_as_before_after_the_uninstall(self):
        # pacman -S marks every name it reinstalls as explicit, and the keep-list pin marks dependencies explicit:
        # both are undone, or the package manager would never clean those dependencies up again.
        fake, engine = self.gnome_host()
        fake.explicit = {'gnome-shell', 'gdm', 'vim', 'linux'}
        engine.packages.install = system.Packages.install.__get__(engine.packages)
        before = fake.explicit & fake.db
        desktops.remove(engine)
        self.assertIn('networkmanager', fake.explicit)  # protected while the removal runs
        engine.uninstall()
        self.assertTrue({'gnome-shell', 'gdm', 'nautilus', 'mutter', 'gjs'} <= fake.db)
        self.assertEqual(fake.explicit & fake.db, before)

    def test_the_reinstall_brings_back_only_what_was_removed(self):
        # The removal list already holds the weak dependencies that went; dnf would add new ones of its own on the
        # reinstall (libdnf5-plugin-expired-pgp-keys, seen on Fedora 45 after a KDE replace).
        fake, engine = self.gnome_host()
        asked = []
        plain = engine.packages.install

        def install(names, upgrade=True, log=None, **kw):
            asked.append((sorted(names), kw.get('weak', True)))
            plain(names, upgrade, log)
        engine.packages.install = install
        desktops.remove(engine)
        asked.clear()
        engine.uninstall()
        self.assertTrue(asked and all(weak is False for names, weak in asked if 'gnome-shell' in names), asked)

    def test_fedora_installs_without_weak_dependencies_when_asked(self):
        calls = []
        def run(args, **kw):
            calls.append(list(args))
            return subprocess.CompletedProcess(args, 0, '', '')
        system.Packages('fedora', run).install(['gnome-shell'], upgrade=False, weak=False)
        self.assertIn('--setopt=install_weak_deps=False', calls[-1])
        system.Packages('fedora', run).install(['gnome-shell'])
        self.assertNotIn('--setopt=install_weak_deps=False', calls[-1])

    def test_the_persons_settings_of_a_removed_desktop_come_back(self):
        # pacman keeps an edited config as .pacsave (rpm: .rpmsave; apt purge deletes it) and a reinstall puts the
        # default in its place: the person's login settings would be lost.
        fake, engine = self.gnome_host()
        fake.files = {'gdm': ['/etc/gdm/', '/etc/gdm/custom.conf', '/etc/pam.d/gdm-autologin', '/usr/bin/gdm']}
        mine = '[daemon]\nAutomaticLoginEnable=True\nAutomaticLogin=tester\n'
        self.put('etc/gdm/custom.conf', mine)
        self.put('etc/pam.d/gdm-autologin', 'auth required pam_permit.so\n')
        self.put('etc/pam.d/other.pacsave', 'the persons own, from long ago')
        desktops.remove(engine)
        (self.root/'etc/gdm/custom.conf').rename(self.root/'etc/gdm/custom.conf.pacsave')  # what pacman -Rns does
        (self.root/'etc/pam.d/gdm-autologin').unlink()

        def reinstall(names, upgrade=True, log=None, **kw):
            fake.db.update(names)
            self.put('etc/gdm/custom.conf', '# GDM configuration storage\n')
            self.put('etc/pam.d/gdm-autologin', 'auth required pam_permit.so\n')
        engine.packages.install = reinstall
        self.assertEqual(engine.uninstall(), [])
        self.assertEqual((self.root/'etc/gdm/custom.conf').read_text(), mine)
        self.assertFalse((self.root/'etc/gdm/custom.conf.pacsave').exists())
        self.assertEqual((self.root/'etc/pam.d/other.pacsave').read_text(), 'the persons own, from long ago')

    def test_switching_the_login_screen_never_takes_folders_it_shares_with_the_system(self):
        # The LightDM install once had no list of /etc before it: its uninstall deleted all of /etc/pam.d.
        fake, engine = self.gnome_host()
        fake.files.update({'lightdm': ['/etc/pam.d/', '/etc/pam.d/lightdm', '/etc/lightdm/', '/etc/lightdm/lightdm.conf']})
        self.put('etc/pam.d/system-login', 'auth include system-auth\n')
        self.put('etc/pam.d/sshd', 'auth include system-remote-login\n')
        plain = engine.packages.install

        def install(names, upgrade=True, log=None, **kw):
            plain(names, upgrade, log)
            if 'lightdm' in names:
                self.put('etc/pam.d/lightdm', 'auth include system-login\n')
                self.put('etc/lightdm/lightdm.conf', '[Seat:*]\n')
        engine.packages.install = install
        desktops.remove(engine)
        greeter = [e for e in engine.receipt.data['entries'] if e['kind'] == 'packages'][-1]
        self.assertIn('lightdm', greeter['added'])
        self.assertIn('/etc/pam.d', greeter['state_before'])
        engine.uninstall()
        self.assertTrue((self.root/'etc/pam.d/system-login').is_file())
        self.assertTrue((self.root/'etc/pam.d/sshd').is_file())
        self.assertFalse((self.root/'etc/lightdm').exists())  # LightDM's own folder, made by the install, goes

    def test_the_x_servers_cache_in_roots_home_goes_with_lightdm(self):
        # GDM's greeter is Wayland; LightDM starts an X server as root, which keeps a shader cache in /root/.cache.
        fake, engine = self.gnome_host()
        self.put('root/.cache/pip/x', 'roots own')
        desktops.remove(engine)
        self.put('root/.cache/mesa_shader_cache/index', 'x')
        self.put('root/.cache/mesa_shader_cache/2a/ab', 'x')
        engine.uninstall()
        self.assertFalse((self.root/'root/.cache/mesa_shader_cache').exists())
        self.assertTrue((self.root/'root/.cache/pip/x').exists())

    def test_a_login_screen_that_is_already_the_replacement_stays(self):
        # Fedora KDE installs from before Plasma Login use SDDM, which is also what replaces a removed login screen.
        fake = FakeHost('arch', installed={'base', 'linux', 'networkmanager', 'plasma-workspace', 'kwin', 'sddm'},
                        requires={'plasma-workspace': ['kwin']})
        fake.groups = {'plasma': ['plasma-workspace', 'kwin', 'sddm']}
        self.put('etc/passwd', 'root:x:0:0::/root:/bin/bash\ntester:x:1000:1000::/home/tester:/bin/bash\n')
        engine = SystemEngine.engine(self, fake, {'desktop': 'replace', 'remove': ['kde']}, manager='sddm',
                                     desktops={'kde': ['/usr/share/wayland-sessions/plasma.desktop']})
        engine.packages.install = lambda names, upgrade=True, log=None, **kw: fake.db.update(names)
        with unittest.mock.patch.dict(desktops.i18n.REPLACEMENT_MANAGER, {'arch': 'sddm'}), \
                unittest.mock.patch.dict(desktops.GREETER, {'arch': ['sddm']}):
            desktops.remove(engine)
        self.assertFalse({'plasma-workspace', 'kwin'} & fake.db)
        self.assertIn('sddm', fake.db)
        self.assertFalse(any(c[:2] == ['systemctl', 'disable'] and 'sddm.service' in c for c in fake.calls))

    def test_system_support_the_desktop_pulled_in_stays_and_gets_its_reason_back(self):
        # Ubuntu 24.04: removing ubuntu-desktop-minimal took printer drivers, VPN plugins, sound routing, fonts and
        # fingerprint login with it. Those serve any desktop: kept, and as dependencies again after the uninstall.
        fake, engine = self.gnome_host()
        support = ['printer-driver-brlaser', 'network-manager-openvpn', 'pipewire-alsa', 'fonts-noto-cjk', 'fprintd',
                   'power-profiles-daemon', 'xdg-utils']
        fake.requires['gnome-shell'] += support
        fake.db.update(support)
        desktops.remove(engine)
        self.assertFalse({'gnome-shell', 'mutter', 'gjs', 'gdm'} & fake.db)
        self.assertLessEqual(set(support), fake.db)
        engine.uninstall()
        self.assertIn('gnome-shell', fake.db)
        self.assertFalse(set(support) & fake.explicit)

    def test_the_login_screen_link_debian_makes_by_hand_comes_back(self):
        # Ubuntu's gdm3.service has no [Install]: its package links display-manager.service. Disabling LightDM took the
        # only link and enabling gdm3 made none: the uninstall booted to a text console.
        fake, engine = self.gnome_host()
        link = self.root/'etc/systemd/system/display-manager.service'
        link.parent.mkdir(parents=True, exist_ok=True)
        link.symlink_to('/usr/lib/systemd/system/gdm.service')
        desktops.remove(engine)
        link.unlink()  # what systemctl disable lightdm does
        engine.uninstall()
        self.assertEqual(os.readlink(link), '/usr/lib/systemd/system/gdm.service')

    def test_reasons_the_removal_itself_changes_on_packages_that_stay_come_back(self):
        # Ubuntu: removing a metapackage (kde-plasma-desktop) marks what it depends on as manually installed
        # (APT::Never-MarkAuto-Sections), so kde-baseapps and xserver-xorg stayed, now as the person's.
        fake, engine = self.gnome_host()
        fake.db.add('xserver-xorg')
        fake.deps.add('xserver-xorg')
        fake.requires['gdm'] = ['gnome-shell', 'xserver-xorg']
        fake.explicit = {'gnome-shell', 'gdm', 'vim', 'linux'}
        engine.packages.install = system.Packages.install.__get__(engine.packages)
        before = fake.explicit & fake.db
        real = engine.run

        def run(args, **kw):
            result = real(args, **kw)
            if args[:2] == ['pacman', '-Rns'] and 'gdm' in args:
                fake.explicit.add('xserver-xorg')  # the package manager's own doing
                fake.db.add('xserver-xorg')
            return result
        engine.run = run
        desktops.remove(engine)
        engine.uninstall()
        self.assertEqual(fake.explicit & fake.db, before)

    def test_the_new_login_screen_is_linked_even_when_enabling_it_links_nothing(self):
        # Ubuntu: lightdm.service has no [Install] and disabling SDDM removed the link; the purge of SDDM then deletes
        # display-manager.service again (deb-systemd-helper). Nothing started at boot.
        fake, engine = self.gnome_host()
        self.put('usr/lib/systemd/system/lightdm.service', '[Unit]\n')
        link = self.root/'etc/systemd/system/display-manager.service'
        link.parent.mkdir(parents=True, exist_ok=True)
        link.symlink_to('/usr/lib/systemd/system/gdm.service')
        real = engine.run

        def run(args, **kw):
            if args[:2] == ['systemctl', 'disable'] and link.is_symlink():
                link.unlink()
            result = real(args, **kw)
            if args[:2] == ['pacman', '-Rns'] and 'gdm' in args and link.is_symlink():
                link.unlink()  # the purge's own cleanup
            return result
        engine.run = run
        desktops.remove(engine)
        self.assertEqual(os.readlink(link), '/usr/lib/systemd/system/lightdm.service')
        engine.uninstall()
        self.assertEqual(os.readlink(link), '/usr/lib/systemd/system/gdm.service')

    def test_packages_that_were_there_keep_their_install_reason(self):
        # apt-get install marks a package it was asked for as manual, also one GNOME had pulled in already.
        fake = FakeHost(installed={'base', 'git', 'pipewire'})
        fake.explicit = {'base'}
        engine = SystemEngine.engine(self, fake)
        def install(names, upgrade=True, log=None, **kw):
            fake.db.update(names)
            fake.explicit.update(names)
        engine.packages.install = install
        engine.recorded_install(['git', 'pipewire', 'hyprland'])
        engine.uninstall()
        self.assertEqual(fake.db, {'base', 'git', 'pipewire'})
        self.assertEqual(fake.explicit & fake.db, {'base'})

    def test_a_system_account_still_in_use_is_freed_before_it_goes(self):
        # Ubuntu: LightDM's greeter still ran as lightdm when its package went; userdel refused and the account stayed.
        fake = FakeHost(installed={'base'})
        self.put('etc/passwd', 'root:x:0:0::/root:/bin/bash\ntester:x:1000:1000::/home/tester:/bin/bash\n')
        self.put('etc/group', 'root:x:0:\ntester:x:1000:\n')
        engine = SystemEngine.engine(self, fake)
        def install(names, upgrade=True, log=None, **kw):
            fake.db.update(names)
            with open(self.root/'etc/passwd', 'a') as f:
                f.write('lightdm:x:980:980::/var/lib/lightdm:/bin/false\n')
        engine.packages.install = install
        engine.recorded_install(['lightdm'])
        busy = {'lightdm'}
        real = engine.run
        def run(args, **kw):
            if args[0] == 'userdel' and args[-1] in busy:
                return subprocess.CompletedProcess(args, 8, '', f'userdel: user {args[-1]} is currently used by process 2974')
            if args[:3] == ['pkill', '-KILL', '-u']:
                busy.discard(args[3])
            if args[0] == 'userdel':
                text = (self.root/'etc/passwd').read_text()
                (self.root/'etc/passwd').write_text(''.join(l for l in text.splitlines(True) if not l.startswith(args[-1]+':')))
            return real(args, **kw)
        engine.run = run
        engine.uninstall()
        self.assertNotIn('lightdm:', (self.root/'etc/passwd').read_text())

    def test_folders_a_purge_script_empties_away_come_back_while_their_package_stays(self):
        # Ubuntu: dh_apparmor's postrm in lightdm runs "rmdir /etc/apparmor.d/disable"; apparmor owns that folder.
        fake = FakeHost(installed={'base', 'apparmor'})
        fake.files = {'apparmor': ['/etc/apparmor.d/', '/etc/apparmor.d/disable/']}
        (self.root/'etc/apparmor.d/disable').mkdir(parents=True)
        engine = SystemEngine.engine(self, fake)
        engine.packages.install = lambda names, upgrade=True, log=None, **kw: fake.db.update(names)
        engine.recorded_install(['lightdm'])
        real = engine.packages.run
        def run(args, **kw):
            if args[0] == 'pacman' and args[1].startswith('-R') and 'lightdm' in args and '-Rp' not in args:
                (self.root/'etc/apparmor.d/disable').rmdir()
            return real(args, **kw)
        engine.packages.run = run
        engine.uninstall()
        self.assertNotIn('lightdm', fake.db)
        self.assertTrue((self.root/'etc/apparmor.d/disable').is_dir())

    def test_folders_left_by_a_package_someone_else_removed_go_too(self):
        # Fedora: SDDM's install brought qt6-qtwayland-adwaita-decoration (a weak dependency next to GNOME), whose
        # files sit in /usr/lib64/cmake/Qt6Gui that no package owns; the GNOME removal took it as unused, so the
        # uninstall never saw its files and rpm left the folders.
        fake = FakeHost('fedora', installed={'base'})
        fake.files = {'base': ['/usr/', '/usr/lib64/']}
        self.put('usr/lib64/libc.so', '')
        (self.root/'usr/share/empty-before').mkdir(parents=True)
        engine = SystemEngine.engine(self, fake)
        engine.OWNED_MINIMUM = 0
        engine.packages.install = lambda names, upgrade=True, log=None, **kw: (
            fake.db.update(names), self.put('usr/lib64/cmake/Qt6Gui/Plugin.cmake', ''))
        engine.recorded_install(['sddm'])
        fake.db.discard('sddm')
        (self.root/'usr/lib64/cmake/Qt6Gui/Plugin.cmake').unlink()  # removed by another transaction: rpm keeps the folders
        engine.uninstall()
        self.assertFalse((self.root/'usr/lib64/cmake').exists())
        self.assertTrue((self.root/'usr/share/empty-before').is_dir())
        self.assertTrue((self.root/'usr/lib64/libc.so').exists())

    def test_a_folder_its_package_owns_but_that_was_never_there_is_not_made(self):
        # Mint: apparmor owns /etc/apparmor.d/disable, but Mint's image has none; the uninstall must not make it.
        fake = FakeHost(installed={'base', 'apparmor'})
        fake.files = {'apparmor': ['/etc/apparmor.d/', '/etc/apparmor.d/disable/']}
        (self.root/'etc/apparmor.d').mkdir(parents=True)
        engine = SystemEngine.engine(self, fake)
        engine.packages.install = lambda names, upgrade=True, log=None, **kw: fake.db.update(names)
        engine.recorded_install(['lightdm'])
        engine.uninstall()
        self.assertTrue((self.root/'etc/apparmor.d').is_dir())
        self.assertFalse((self.root/'etc/apparmor.d/disable').exists())

    def test_a_desktop_removal_makes_no_folder_that_was_never_there(self):
        fake, engine = self.gnome_host()
        fake.db.add('apparmor')
        fake.files['apparmor'] = ['/etc/apparmor.d/', '/etc/apparmor.d/disable/']
        (self.root/'etc/apparmor.d').mkdir(parents=True)
        desktops.remove(engine)
        engine.uninstall()
        self.assertFalse((self.root/'etc/apparmor.d/disable').exists())

    def test_accounts_a_purge_deletes_come_back_unchanged_before_the_reinstall(self):
        # Ubuntu: gdm3's postrm runs "deluser --system gdm"; the reinstall made gdm again with another UID, at the end.
        fake, engine = self.gnome_host()
        files = {'etc/passwd': 'root:x:0:0::/root:/bin/bash\ngdm:x:120:125:Gnome Display Manager:/var/lib/gdm3:/bin/false\n'
                               'tester:x:1000:1000::/home/tester:/bin/bash\n',
                 'etc/shadow': 'root:*:19000:0:99999:7:::\ngdm:*:19000:0:99999:7:::\ntester:$y$secret:19000:0:99999:7:::\n',
                 'etc/group': 'root:x:0:\ngdm:x:125:\ntester:x:1000:\n',
                 'etc/gshadow': 'root:*::\ngdm:!::\ntester:!::\n'}
        for path, text in files.items():
            self.put(path, text)
        def drop_gdm():
            for path in files:
                lines = (self.root/path).read_text().splitlines(True)
                (self.root/path).write_text(''.join(l for l in lines if not l.startswith('gdm:')))
        real = engine.run
        def run(args, **kw):
            result = real(args, **kw)
            if args[:2] == ['pacman', '-Rns'] and 'gdm' in args:
                drop_gdm()  # its purge script
            return result
        engine.run = run
        install = engine.packages.install
        def reinstall(names, upgrade=True, log=None, **kw):
            install(names, upgrade, log)
            if 'gdm' in names and 'gdm:' not in (self.root/'etc/passwd').read_text():
                with open(self.root/'etc/passwd', 'a') as f:  # its postinst, when the account is missing
                    f.write('gdm:x:131:131:Gnome Display Manager:/var/lib/gdm3:/bin/false\n')
        engine.packages.install = reinstall
        desktops.remove(engine)
        self.assertNotIn('gdm:', (self.root/'etc/passwd').read_text())
        engine.uninstall()
        for path, text in files.items():
            self.assertEqual((self.root/path).read_text(), text, path)

    def test_a_receipt_without_the_folder_list_deletes_no_folder(self):
        # Receipts written by the release that had the bug above: their uninstall must not delete shared folders.
        fake, engine = self.gnome_host()
        self.put('etc/pam.d/system-login', 'auth include system-auth\n')
        entry = {'kind': 'packages', 'added': ['lightdm']}
        fake.files['lightdm'] = ['/etc/pam.d/lightdm']
        self.assertEqual(engine.leftovers(entry, ['lightdm']), [])
        self.assertTrue((self.root/'etc/pam.d/system-login').is_file())

    def test_refuses_when_simulation_takes_the_network(self):
        # The keep-list is pinned first, so only a target itself can still take it.
        fake, engine = self.gnome_host()
        fake.groups['gnome'].append('networkmanager')
        with self.assertRaisesRegex(desktops.RemovalRefused, 'networkmanager'):
            desktops.remove(engine)
        self.assertIn('gdm', fake.db)  # nothing removed
        self.assertFalse(any(c[:2] == ['pacman', '-Rns'] and '--print' not in c for c in fake.calls))

    def stand_in_host(self, wanted, still=False):
        """apt's preview asks for providers of what GNOME Shell provided; the install may not satisfy it."""
        engine = SystemEngine.engine(self, FakeHost('debian'))
        installed = []
        engine.recorded_install = lambda names, upgrade=True: installed.append(list(names))
        def run(args, **kw):
            plan = 'Purg gnome-shell [46]\nPurg update-notifier-common [3]\n'
            if still or not installed:
                plan += ''.join(f'Inst {n} (1)\n' for n in wanted)
            return subprocess.CompletedProcess(args, 0, plan, '')
        engine.run = run
        return engine, installed

    def test_a_debian_removal_installs_and_records_the_stand_ins_apt_wants_first(self):
        # Ubuntu 24.04: Software Updater stays and needs a polkit agent and a notification daemon, which GNOME Shell
        # provided. Installed as a recorded install, the uninstall takes them away again once GNOME is back.
        engine, installed = self.stand_in_host(['notification-daemon', 'policykit-1-gnome'])
        removal = desktops.Remover(engine).simulate(['gnome-shell'])
        self.assertEqual(installed, [['notification-daemon', 'policykit-1-gnome']])
        self.assertEqual(removal, ['gnome-shell', 'update-notifier-common'])

    def test_refuses_a_debian_removal_that_still_wants_to_install_after_the_stand_ins(self):
        engine, installed = self.stand_in_host(['xfconf-gsettings-backend'], still=True)
        with self.assertRaisesRegex(desktops.RemovalRefused, 'xfconf-gsettings-backend'):
            desktops.Remover(engine).simulate(['gnome-shell'])

    def test_refuses_a_debian_removal_that_wants_a_whole_other_desktop_in_its_place(self):
        engine, installed = self.stand_in_host([f'xfce4-part{i}' for i in range(9)])
        with self.assertRaisesRegex(desktops.RemovalRefused, 'xfce4-part0'):
            desktops.Remover(engine).simulate(['gnome-shell'])
        self.assertEqual(installed, [])

    def test_the_stand_ins_go_after_the_desktop_is_back(self):
        fake = FakeHost('debian', installed={'base', 'gnome-shell', 'update-manager'},
                        requires={'update-manager': ['base']})
        self.put('etc/passwd', 'root:x:0:0::/root:/bin/bash\ntester:x:1000:1000::/home/tester:/bin/bash\n')
        engine = SystemEngine.engine(self, fake, {'desktop': 'replace', 'remove': ['gnome']},
                                     desktops={'gnome': ['/usr/share/wayland-sessions/gnome.desktop']})
        engine.packages.install = lambda names, upgrade=True, log=None, **kw: fake.db.update(names)
        real = engine.run
        def run(args, **kw):
            if args[:3] == ['apt-get', '-s', 'purge']:
                wanted = '' if 'policykit-1-gnome' in fake.db else 'Inst policykit-1-gnome (1)\n'
                return subprocess.CompletedProcess(args, 0, 'Purg gnome-shell [46]\n'+wanted, '')
            return real(args, **kw)
        engine.run = run
        desktops.remove(engine)
        self.assertEqual(fake.db, {'base', 'update-manager', 'policykit-1-gnome'})
        engine.uninstall()
        self.assertEqual(fake.db, {'base', 'update-manager', 'gnome-shell'})

    def test_omarchy_is_never_removed_automatically(self):
        fake, engine = self.gnome_host()
        engine.plan['remove'] = ['omarchy']
        engine.host['desktops'] = {'omarchy': ['/usr/share/omarchy']}
        with self.assertRaisesRegex(desktops.RemovalRefused, 'two-step'):
            desktops.remove(engine)



class Cycles(Root):
    def test_dependency_cycle_is_removed_as_a_group(self):
        fake = FakeHost(installed={'base', 'user-app'},
                        requires={'cairo': ['freetype2'], 'freetype2': ['harfbuzz'], 'harfbuzz': ['freetype2'],
                                  'user-app': ['libpng'], 'pango': ['cairo', 'libpng']})
        engine = SystemEngine.engine(self, fake)
        engine.packages.install = lambda names, upgrade=True, log=None, **kw: fake.db.update({'pango', 'cairo', 'freetype2', 'harfbuzz', 'libpng'})
        engine.install_packages()
        notes = engine.uninstall()
        self.assertEqual(fake.db, {'base', 'user-app', 'libpng'})
        self.assertIn('libpng', notes[0])

    def test_an_install_killed_while_packages_install_is_still_undone(self):
        # Mint 27: apt hung, the install was killed and the restart came before the receipt knew the packages.
        fake = FakeHost(installed={'base'})
        engine = SystemEngine.engine(self, fake)
        on_disk = {}
        def install(names, upgrade=True, log=None, **kw):
            fake.db.update({'git', 'pavucontrol'})
            on_disk['receipt'] = (self.root/'var/lib/quickintosh/receipt.json').read_text()  # the kill comes now
            raise KeyboardInterrupt
        engine.packages.install = install
        with self.assertRaises(KeyboardInterrupt):
            engine.install_packages()
        (self.root/'var/lib/quickintosh/receipt.json').write_text(on_disk['receipt'])
        SystemEngine.engine(self, fake).uninstall()
        self.assertEqual(fake.db, {'base'})

    def test_an_install_that_adds_nothing_leaves_no_packages_entry(self):
        fake = FakeHost(installed={'base', 'git'})
        engine = SystemEngine.engine(self, fake)
        engine.packages.install = lambda names, upgrade=True, log=None, **kw: None
        engine.install_packages()
        self.assertFalse(engine.receipt.has('packages'))
        self.assertEqual(list((self.root/'var/lib/quickintosh').glob('folders-*')), [])

    def test_package_managers_never_get_the_terminal(self):
        # apt takes over a terminal it is given; under sudo-rs that stops it for good.
        for family in ('arch', 'fedora', 'debian'):
            seen = []
            def run(args, **kw):
                seen.append((args[0], kw.get('stdin')))
                return subprocess.CompletedProcess(args, 0, '', '')
            packages = system.Packages(family, run)
            packages.install(['a'])
            packages.remove_one('a')
            packages.remove_bulk(['a', 'b'])
            self.assertEqual({stdin for _, stdin in seen}, {subprocess.DEVNULL}, (family, seen))

    def test_a_debian_uninstall_never_installs_anything(self):
        # Ubuntu 26.04: apt-get purge dconf-gsettings-backend installed xfconf to stand in for it, and the uninstall
        # left 10 packages behind. dpkg only removes; what something kept still needs stays, with a note.
        fake = FakeHost('debian', installed={'base', 'user-app'},
                        requires={'pavucontrol': ['libgtk', 'gsettings-backend'], 'libgtk': ['gsettings-backend'],
                                  'user-app': ['libheif'], 'libheif': ['libaom']})
        engine = SystemEngine.engine(self, fake)
        engine.packages.install = lambda names, upgrade=True, log=None, **kw: fake.db.update(
            {'pavucontrol', 'libgtk', 'gsettings-backend', 'libheif', 'libaom'})
        engine.install_packages()
        notes = engine.uninstall()
        self.assertEqual(fake.db, {'base', 'user-app', 'libheif', 'libaom'})
        self.assertFalse([c for c in fake.calls if c[0] == 'apt-get'])
        self.assertIn('kept packages still needed by other software: libaom libheif', notes)

    def test_system_accounts_from_removed_packages_go(self):
        fake = FakeHost(installed={'base'})
        self.put('etc/passwd', 'root:x:0:0::/root:/bin/bash\ntester:x:1000:1000::/home/tester:/bin/bash\n')
        self.put('etc/group', 'root:x:0:\n')
        engine = SystemEngine.engine(self, fake)
        def install(names, upgrade=True, log=None, **kw):
            fake.db.add('avahi')
            with open(self.root/'etc/passwd', 'a') as f:
                f.write('avahi:x:900:900::/:/usr/bin/nologin\nrtkit:x:901:901::/:/usr/bin/nologin\n')
            self.put('usr/lib/sysusers.d/rtkit.conf', 'u rtkit - "RealtimeKit"\n')  # still declared: kept
        engine.packages.install = install
        engine.install_packages()
        engine.uninstall()
        self.assertIn(['userdel', 'avahi'], fake.calls)
        self.assertNotIn(['userdel', 'rtkit'], fake.calls)
        self.assertNotIn(['userdel', 'tester'], fake.calls)



import re  # noqa: E402
from pathlib import Path as _Path  # noqa: E402
ROOT = _Path(__file__).resolve().parents[1]


class WizardText(unittest.TestCase):
    def test_every_word_the_window_shows_is_translated(self):
        import i18n
        qml = (ROOT/'installer/wizard/shell.qml').read_text()
        keys = set(re.findall(r'tr\("([a-z_]+)"\)', qml))
        pages = re.search(r'pages: \[([^\]]*)\]', qml).group(1)
        for page in re.findall(r'"(\w+)"', pages):
            keys |= {'step_'+page, 'title_'+page}
        for prefix in re.findall(r'tr\("([a-z]+_)" \+ modelData\)', qml):
            if prefix == 'q_':
                keys |= {'q_'+a for a in i18n.APPS}
        missing = sorted(k for k in keys if k not in i18n.STRINGS)
        self.assertEqual(missing, [])
        for key, values in i18n.STRINGS.items():
            self.assertEqual(len(values), 3, key)
            self.assertTrue(all(values), key)
        self.assertNotIn('Style.', qml)
        self.assertNotIn('style.', qml)  # Text.style is a built-in enum and would shadow it
        # An id equal to a property or function of the window hides it (summary() once listed a page as apps).
        ids = set(re.findall(r'\bid: (\w+)', qml))
        members = set(re.findall(r'^    (?:readonly )?property \w+ (\w+)', qml, re.M)) | set(re.findall(r'^    function (\w+)', qml, re.M))
        self.assertEqual(ids & members, set())



class Daemons(Root):
    def test_daemons_of_removed_packages_are_stopped_kept_ones_run(self):
        fake = FakeHost(installed={'base', 'user-app'}, requires={'user-app': ['dbus-lib']})
        engine = SystemEngine.engine(self, fake)
        def install(names, upgrade=True, log=None, **kw):
            fake.db.update({'polkit', 'dbus-lib'})
            self.put('usr/lib/systemd/system/polkit.service', '[Service]')
            self.put('usr/lib/systemd/system/dbus-lib.socket', '[Socket]')
        engine.packages.install = install
        fake.files = {'polkit': ['/usr/lib/systemd/system/polkit.service', '/usr/lib/systemd/system/polkit-initrd.service'],
                      'dbus-lib': ['/usr/lib/systemd/system/dbus-lib.socket']}
        engine.install_packages()
        real_remove = engine.packages.remove_one
        def remove_one(name, log=None):
            real_remove(name, log)
            for path in fake.files.get(name, []):
                (self.root/path.lstrip('/')).unlink(missing_ok=True)
        engine.packages.remove_one = remove_one
        engine.uninstall()
        stops = [c for c in fake.calls if c[:2] == ['systemctl', 'stop']]
        self.assertEqual(stops, [['systemctl', 'stop', 'polkit-initrd.service'], ['systemctl', 'stop', 'polkit.service']])



class GeneratedIndexes(Root):
    def cycle(self, tool_before):
        fake = FakeHost(installed={'base'} | ({'desktop-file-utils'} if tool_before else set()))
        if tool_before:
            self.put('usr/bin/update-desktop-database', '')
        engine = SystemEngine.engine(self, fake)
        def install(names, upgrade=True, log=None, **kw):
            fake.db.update({'desktop-file-utils', 'hicolor-icon-theme'})
            self.put('usr/bin/update-desktop-database', '')
            self.put('usr/share/applications/mimeinfo.cache', 'index')  # the package hook's output
            self.put('usr/share/icons/hicolor/icon-theme.cache', 'index')
        engine.packages.install = install
        fake.files = {'desktop-file-utils': ['/usr/bin/update-desktop-database']}
        engine.install_packages()
        real_remove = engine.packages.remove_one
        def remove_one(name, log=None):
            real_remove(name, log)
            for path in fake.files.get(name, []):
                (self.root/path.lstrip('/')).unlink(missing_ok=True)
        engine.packages.remove_one = remove_one
        engine.uninstall()
        return fake

    def test_an_index_whose_tool_was_removed_goes(self):
        self.cycle(tool_before=False)
        self.assertFalse((self.root/'usr/share/applications/mimeinfo.cache').exists())
        self.assertFalse((self.root/'usr/share/icons/hicolor/icon-theme.cache').exists())

    def test_an_index_whose_tool_stays_is_rebuilt(self):
        fake = self.cycle(tool_before=True)
        self.assertIn(['update-desktop-database', '-q', '/usr/share/applications'], fake.calls)
        self.assertFalse((self.root/'usr/share/icons/hicolor/icon-theme.cache').exists())


class PackageLeftovers(Root):
    def test_what_removed_packages_leave_in_their_folders_goes(self):
        fake = FakeHost(installed={'base'})
        fake.files = {'base': ['/usr/', '/usr/share/', '/usr/share/icons/', '/etc/', '/etc/systemd/', '/etc/systemd/user/'],
                      'adwaita': ['/usr/share/icons/Adwaita/', '/usr/share/icons/Adwaita/index.theme'],
                      'pipewire': ['/usr/lib/systemd/user/pipewire.socket', '/usr/lib64/gbm/dri_gbm.so',
                                   '/usr/lib64/spa-0.2/jack/libspa-jack.so'],  # rpm makes their folders, unowned
                      'dconf': ['/etc/dconf/', '/etc/dconf/db/', '/etc/dconf/db/local.d/', '/etc/dconf/db/local.d/00-x']}
        for path in ('usr/share/icons/user-made-before', 'etc/dconf/../hostname'):
            self.put(path, 'mine')
        old = time.time() - 3600
        os.utime(self.root/'usr/share/icons/user-made-before', (old, old))
        engine = SystemEngine.engine(self, fake)
        engine.OWNED_MINIMUM = 1  # the fake database is small
        def install(names, upgrade=True, log=None, **kw):
            fake.db.update({'adwaita', 'pipewire', 'dconf'})
            for name in ('adwaita', 'pipewire', 'dconf'):
                for path in fake.files[name]:
                    if not path.endswith('/'):
                        self.put(path.lstrip('/'), 'packaged')
            # Package hooks and the running system, after the install.
            self.put('usr/share/icons/Adwaita/icon-theme.cache', 'index')
            self.put('etc/dconf/db/local', 'compiled')
            self.put('etc/dconf/db/local.d/00-x.pacsave', 'edited by the admin')
            (self.root/'etc/systemd/user/sockets.target.wants').mkdir(parents=True)
            (self.root/'etc/systemd/user/sockets.target.wants/pipewire.socket').symlink_to('/usr/lib/systemd/user/pipewire.socket')
            (self.root/'etc/systemd/user/sockets.target.wants/user-own.socket').symlink_to('/usr/lib/systemd/user/user-own.socket')
        engine.packages.install = install
        engine.install_packages()
        self.put('usr/share/icons/made-later-in-a-kept-folder', 'not ours to judge')
        real_remove = engine.packages.remove_one
        def remove_one(name, log=None):
            real_remove(name, log)
            for path in fake.files.get(name, []):
                if not path.endswith('/'):
                    (self.root/path.lstrip('/')).unlink(missing_ok=True)
        engine.packages.remove_one = remove_one
        notes = engine.uninstall()
        left = sorted(str(p.relative_to(self.root)) for p in self.root.rglob('*') if 'var/lib/quickintosh' not in str(p))
        self.assertNotIn('usr/share/icons/Adwaita', left)
        self.assertNotIn('etc/dconf/db/local', left)
        self.assertNotIn('usr/lib64/gbm', left)
        self.assertNotIn('usr/lib64/spa-0.2', left)
        self.assertNotIn('etc/systemd/user/sockets.target.wants/pipewire.socket', left)
        for kept in ('usr/share/icons/user-made-before', 'usr/share/icons/made-later-in-a-kept-folder', 'etc/hostname',
                     'etc/dconf/db/local.d/00-x.pacsave', 'etc/systemd/user/sockets.target.wants/user-own.socket'):
            self.assertIn(kept, left)
        self.assertTrue(any('00-x.pacsave' in note for note in notes), notes)

    def test_folders_another_package_owns_go_when_the_install_made_them(self):
        # Fedora 45: filesystem owns /usr/share/locale/bar and the cloud image has no such folder; a removed package
        # made it for its translation, and rpm keeps a folder another package owns.
        fake = FakeHost(installed={'filesystem'})  # the fake lists files the pacman way; the rule is the same
        fake.files = {'filesystem': ['/usr', '/usr/share', '/usr/share/locale', '/usr/share/locale/fr',
                                     '/usr/share/locale/fr/LC_MESSAGES', '/usr/share/locale/bar', '/usr/share/locale/bar/LC_MESSAGES',
                                     '/usr/share/locale/de', '/usr/share/locale/de/LC_MESSAGES'],
                      'gtk': ['/usr/share/locale/bar/LC_MESSAGES/gtk.mo', '/usr/share/locale/fr/LC_MESSAGES/gtk.mo',
                              '/usr/share/locale/de/LC_MESSAGES/gtk.mo']}
        (self.root/'usr/share/locale/fr/LC_MESSAGES').mkdir(parents=True)  # there before, empty: stays
        self.put('usr/share/locale/de/LC_MESSAGES/other.mo', 'kept by another package')
        engine = SystemEngine.engine(self, fake)
        engine.OWNED_MINIMUM = 1
        def install(names, upgrade=True, log=None, **kw):
            fake.db.add('gtk')
            for path in fake.files['gtk']:
                self.put(path.lstrip('/'), 'packaged')
        engine.packages.install = install
        engine.install_packages()
        def remove_one(name, log=None):
            fake.db.discard(name)
            for path in fake.files.get(name, []):
                (self.root/path.lstrip('/')).unlink(missing_ok=True)
        engine.packages.remove_one = remove_one
        engine.uninstall()
        self.assertFalse((self.root/'usr/share/locale/bar').exists())
        self.assertTrue((self.root/'usr/share/locale/fr/LC_MESSAGES').is_dir())
        self.assertTrue((self.root/'usr/share/locale/de/LC_MESSAGES/other.mo').exists())
        self.assertFalse((self.root/'var/lib/quickintosh').exists())  # the folder list goes with the receipt

    def test_top_folders_and_an_unanswered_database_are_never_judged(self):
        fake = FakeHost(installed={'base'})
        engine = SystemEngine.engine(self, fake)
        self.put('usr/lib/made-after', 'x')
        self.put('etc/made-after', 'x')
        # dpkg -L starts with "/." and lists /usr; an empty answer means the query failed.
        self.assertEqual(engine.package_leftovers(['/.', '/usr', '/usr/lib', '/etc'], 0), [])
        self.assertTrue((self.root/'usr/lib/made-after').exists() and (self.root/'etc/made-after').exists())
        engine.OWNED_MINIMUM = 0
        engine.package_leftovers(['/.', '/usr', '/usr/lib', '/etc'], 0)
        self.assertTrue((self.root/'usr/lib/made-after').exists() and (self.root/'etc/made-after').exists())


class SelinuxModules(Root):
    def test_a_module_a_removed_package_left_goes_others_stay(self):
        fake = FakeHost(family='fedora', installed={'base'})
        fake.modules = {('100', 'base'), ('100', 'flatpak'), ('400', 'mine')}
        self.put('usr/sbin/semodule', '')
        engine = SystemEngine.engine(self, fake)
        def install(names, upgrade=True, log=None, **kw):
            fake.db.add('flatpak-selinux')
            fake.modules.add(('200', 'flatpak'))  # its scriptlet installs this and never removes it
        engine.packages.install = install
        engine.install_packages()
        fake.modules.add(('400', 'added-by-hand-later'))
        engine.uninstall()
        self.assertEqual(fake.modules, {('100', 'base'), ('100', 'flatpak'), ('400', 'mine'), ('400', 'added-by-hand-later')})

    def test_the_generated_run_labels_module_is_rebuilt_when_a_scriptlet_deleted_it(self):
        fake = FakeHost(family='fedora', installed={'base'})
        fake.modules = {('100', 'base'), ('400', 'extra_varrun')}
        self.put('usr/sbin/semodule', '')
        self.put('usr/libexec/selinux/varrun-convert.sh', '')
        self.put('etc/selinux/config', 'SELINUX=enforcing\nSELINUXTYPE=targeted\n')
        engine = SystemEngine.engine(self, fake)
        def install(names, upgrade=True, log=None, **kw):
            fake.db.add('flatpak-selinux')
            fake.modules.add(('200', 'flatpak'))
        engine.packages.install = install
        engine.install_packages()
        fake.modules.discard(('400', 'extra_varrun'))  # what the flatpak-selinux scriptlets do
        engine.uninstall()
        self.assertIn(['/usr/libexec/selinux/varrun-convert.sh', 'targeted'], fake.calls)
        self.assertNotIn(('200', 'flatpak'), fake.modules)


class HardwareDatabase(Root):
    def cycle(self, where):
        fake = FakeHost(installed={'base'})
        self.put('usr/bin/systemd-hwdb', '')
        self.put(where, 'compiled')
        engine = SystemEngine.engine(self, fake)
        engine.packages.install = lambda names, upgrade=True, log=None, **kw: fake.db.add('libmtp')
        engine.install_packages()
        engine.uninstall()
        return [c for c in fake.calls if c[0] == 'systemd-hwdb']

    def test_rebuilt_where_the_distribution_keeps_it(self):
        self.assertEqual(self.cycle('etc/udev/hwdb.bin'), [['systemd-hwdb', 'update']])

    def test_debian_keeps_it_under_usr(self):
        self.assertEqual(self.cycle('usr/lib/udev/hwdb.bin'), [['systemd-hwdb', 'update', '--usr']])


class MimeDatabase(Root):
    def test_the_generated_database_goes_with_its_tool_and_other_packages_sources_stay(self):
        fake = FakeHost(installed={'base', 'systemd'})
        fake.files = {'base': ['/usr/', '/usr/share/'],
                      'systemd': ['/usr/share/mime/', '/usr/share/mime/packages/', '/usr/share/mime/packages/io.systemd.xml'],
                      'shared-mime-info': ['/usr/bin/update-mime-database', '/usr/share/mime/packages/freedesktop.org.xml']}
        self.put('usr/share/mime/packages/io.systemd.xml', 'source')
        engine = SystemEngine.engine(self, fake)
        engine.OWNED_MINIMUM = 1
        def install(names, upgrade=True, log=None, **kw):
            fake.db.add('shared-mime-info')
            for path in fake.files['shared-mime-info']:
                self.put(path.lstrip('/'), 'packaged')
            for path in ('mime.cache', 'aliases', 'application/pdf.xml', 'text/plain.xml', 'io.systemd.made-by-hook.xml'):
                self.put('usr/share/mime/'+path, 'generated')  # update-mime-database output, owned by nobody
        engine.packages.install = install
        engine.install_packages()
        real_remove = engine.packages.remove_one
        def remove_one(name, log=None):
            real_remove(name, log)
            for path in fake.files.get(name, []):
                (self.root/path.lstrip('/')).unlink(missing_ok=True)
        engine.packages.remove_one = remove_one
        engine.uninstall()
        left = sorted(str(p.relative_to(self.root/'usr/share/mime')) for p in (self.root/'usr/share/mime').rglob('*'))
        self.assertEqual(left, ['packages', 'packages/io.systemd.xml'])


class DistroOutput(unittest.TestCase):
    def test_dnf5_table_with_plain_byte_sizes(self):
        # Fedora 45, LC_ALL=C dnf remove --assumeno nano
        out = """Package              Arch   Version      Repository      Size
Removing:
 nano                x86_64 0:9.2-1.fc45 fedora       2.9 MiB
Removing dependent packages:
 nano-default-editor noarch 0:9.2-1.fc45 fedora     514.0   B

Transaction Summary:
 Removing:           2 packages
"""
        self.assertEqual(desktops.dnf_names(out), ['nano', 'nano-default-editor'])



class Groups(unittest.TestCase):
    def test_app_store_always_gets_flatpak(self):
        for apps in ({'spotify': True}, {'spotify': False, 'bluetooth': False}):
            for family in ('arch', 'fedora', 'debian'):
                names = system.package_names(family, system.wanted_groups({'apps': apps}, {'family': family}))
                self.assertIn('flatpak', names)
        self.assertNotIn('bluez', system.package_names('arch', system.wanted_groups({'apps': {'bluetooth': False}}, {})))



class Answers(Root):
    def test_unattended_answers_cannot_remove_omarchy(self):
        host = {'name': 'Omarchy', 'family': 'arch', 'display_manager': 'greetd', 'desktops': {'omarchy': [], 'gnome': []},
                'removable': ['gnome']}
        answers, plan = self.root/'answers.json', self.root/'plan.json'
        with unittest.mock.patch.object(apply.detect, 'host', return_value=host), \
             unittest.mock.patch.dict(os.environ, {'USER': 'tester'}):
            answers.write_text(json.dumps({'desktop': 'replace', 'remove': ['omarchy']}))
            with self.assertRaisesRegex(SystemExit, 'cannot remove: omarchy'):
                apply.main(['answers', str(answers), str(plan)])
            self.assertFalse(plan.exists())
            answers.write_text(json.dumps({'desktop': 'replace', 'remove': ['gnome'], 'apps': {'ardia': True, 'bogus': True}}))
            self.assertEqual(apply.main(['answers', str(answers), str(plan)]), 0)
        written = json.loads(plan.read_text())
        self.assertEqual((written['desktop'], written['remove'], written['apps']['ardia']), ('replace', ['gnome'], True))
        self.assertNotIn('bogus', written['apps'])



class SameAsUpdater(Root):
    def test_cache_file_matches_the_updater_so_updates_never_rewrite_it(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location('quickintosh_update', ROOT/'arch/update.py')
        update = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(update)
        fake = FakeHost(installed={'base'})
        engine = SystemEngine.engine(self, fake)
        engine.binary_cache(apply.CACHE_URL, apply.CACHE_KEY)
        self.assertEqual((self.root/'etc/nix/quickintosh.conf').read_text(), update.cache_config())
        source = (ROOT/'installer/install.sh.in').read_text()
        self.assertIn('cache_url='+apply.CACHE_URL+'\n', source)
        self.assertIn('cache_key='+apply.CACHE_KEY+'\n', source)



class SameAsRegister(unittest.TestCase):
    def test_start_script_and_session_entry_match_register_py(self):
        sys.path.insert(0, str(ROOT/'arch'))
        import register
        self.assertEqual(system.START, register.START)
        self.assertEqual(system.ENTRY, register.ENTRY)
        self.assertIn('/var/lib/quickintosh/uninstalling', system.START)
        self.assertIn('/var/lib/quickintosh/uninstalling', system.TTY_AUTOSTART)


if __name__ == '__main__':
    unittest.main()
