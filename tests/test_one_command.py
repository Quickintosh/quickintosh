"""Only temp-home activation and syntax checks. No system changes or authentication."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'arch'))
import register
import standalone
import spotify_setup
from install import Activation


class Installer(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.work=Path(work.name)
        self.home=self.work/'home'
        self.home.mkdir()
        self.bundle=self.work/'test'
        for sub in ['runtime/bin','runtime/share/applications','scripts','config','hypr']:
            (self.bundle/sub).mkdir(parents=True)
        for name in ['quickintosh','Hyprland','python3']:
            (self.bundle/'runtime/bin'/name).touch(mode=0o755)
        for name in ['shells','rices']:
            (self.bundle/'config'/(name+'.json')).write_text('{}')
        (self.bundle/'hypr/hyprland.lua').write_text('dofile(os.getenv("HOME").."/.config/hypr/cursor-locate.lua")')

    def test_reuse_only_complete_current_nixos_registration(self):
        config=self.home/'configuration.nix'
        current=self.home/'generation'
        profile=self.home/'profile'
        profile.symlink_to(current)
        config.write_text(register.insert_module('{...}: {\n imports = [];\n}',(ROOT/'arch/session.nix').read_text()))
        for file in ('sw/bin/kdeconnect-cli','sw/bin/kdeconnect-app','etc/pam.d/quickintosh-lock','sw/bin/start-quickintosh'):
            path=current/file
            path.parent.mkdir(parents=True,exist_ok=True)
            path.touch(mode=0o755)
        path.write_text('launcher="$HOME/.local/bin/start-quickintosh"')
        with patch.object(register,'configuration',return_value=config):
            self.assertTrue(standalone.registered(config,current,profile))
            self.assertFalse(standalone.registered(config,current,self.home))
            (current/'etc/pam.d/quickintosh-lock').unlink()
            self.assertFalse(standalone.registered(config,current,profile))
            (current/'etc/pam.d/quickintosh-lock').touch()
            config.write_text('{...}: {\n imports = [];\n}')
            self.assertFalse(standalone.registered(config,current,profile))

    def test_platform(self):
        src=(ROOT/'installer/install.sh.in').read_text().split('\nmain()')[0]
        release=self.work/'os-release'
        for text,expected in [
             ('ID=arch','arch'), ('ID=nixos\nID_LIKE=arch','nixos'),
             ('ID=cachyos','arch'), ('ID=endeavouros','arch'), ('ID=omarchy\nID_LIKE=arch','arch'),
             ('ID=manjaro\nID_LIKE="arch linux"','arch'),
             ('ID=fedora','fedora'), ('ID=nobara\nID_LIKE="rhel centos fedora"','fedora'),
             ('ID=ubuntu\nID_LIKE=debian','debian'), ('ID=linuxmint\nID_LIKE="ubuntu debian"','debian'),
             ('ID=pop\nID_LIKE="ubuntu debian"','debian'), ('ID=debian','debian'),
             ('ID=opensuse-tumbleweed\nID_LIKE="opensuse suse"',''), ('ID=gentoo',''), ('ID_LIKE=arch','')]:
            release.write_text(text+'\n')
            p=subprocess.run(['bash','-c',src+'\nplatform "$1"','test',str(release)],text=True,capture_output=True)
            self.assertEqual(p.returncode==0, bool(expected),text+p.stderr)
            self.assertEqual(p.stdout.strip(),expected,text)

    def test_profile(self):
        for name in ('arch','nixos'):
            a=Activation(self.home,name)
            a.activate(self.bundle)
            launcher=self.home/'.local/bin/start-quickintosh'
            self.assertTrue(os.access(launcher,os.X_OK))
            self.assertIn(str(self.bundle/'runtime/bin/python3'),launcher.read_text())
            config=(self.home/'.config/quickintosh/hypr/hyprland.lua').read_text()
            self.assertIn('/.config/quickintosh/hypr/cursor-locate.lua',config)
            for entry in ['.config/hypr','.local/bin/rice-shell','.local/share/dbus-1/services/org.gnome.Nautilus.service',
                          '.config/systemd/user/quickintosh-discord-watch.service']:
                self.assertFalse((self.home/entry).exists())
            a.uninstall()

    def test_legacy_service_skips_only_while_session_holds_lock(self):
        import fcntl,shutil
        if not shutil.which('flock'):
            self.skipTest('requires util-linux')
        activation = Activation(self.home,'nixos')
        activation.activate(self.bundle)
        unit = self.home/'.config/systemd/user/quickintosh-session.service.d/90-quickintosh-isolated.conf'
        command=unit.read_text().split('ExecCondition=')[1].replace('%t',str(self.work)).split()
        self.assertEqual(Path(command[0]).name,'flock')
        command[0],command[-1]=shutil.which('flock'),shutil.which('true')
        with (self.work/'quickintosh-session.lock').open('a') as handle:
            fcntl.flock(handle,fcntl.LOCK_EX)
            self.assertEqual(subprocess.run(command).returncode,1)
        self.assertEqual(subprocess.run(command).returncode,0)
        activation.uninstall()
        self.assertFalse(unit.exists())

    def test_admin_failure(self):
        a=Activation(self.home,'nixos')
        def fail():
            raise ValueError('rebuild failed')
        with self.assertRaises(ValueError):
            a.activate(self.bundle,finalize=fail)
        self.assertFalse((self.home/'.local/bin/start-quickintosh').exists())

    def test_registration(self):
        src='{ pkgs, ... }: {\n  imports = [ ./hardware.nix ];\n}'
        module=(ROOT/'arch/session.nix').read_text()
        data=register.insert_module(src,module)
        self.assertEqual(register.insert_module(data,module),data)
        self.assertIn('./hardware.nix',data)
        old = module.replace('  services.gvfs.package = lib.mkDefault pkgs.gvfs;\n', '')
        legacy = register.insert_module(src, old)
        self.assertNotEqual(legacy,data)
        self.assertEqual(register.insert_module(legacy,module),data)
        with self.assertRaises(ValueError):
            register.insert_module(legacy.replace('pkgs.dbus','pkgs.git'),module)
        for bad in (src.replace('imports','extra'),data.replace('start-quickintosh','edited'),src+src):
            with self.assertRaises(ValueError):
                register.insert_module(bad,module)
        if __import__('shutil').which('nix-instantiate'):
            subprocess.run(['nix-instantiate','--parse','-'],input=data,text=True,stdout=subprocess.DEVNULL,check=True)

    def test_failed_generation_preserves_configuration(self):
        config=self.work/'configuration.nix'
        original='{ ... }: {\n  imports = [ ./hardware.nix ];\n}\n'
        config.write_text(original)
        backups=self.work/'backups'
        with patch.object(register.subprocess, 'run', side_effect=RuntimeError('bad generation')) as rebuild:
            with self.assertRaisesRegex(RuntimeError,'bad generation'):
                register.nixos(config,backups)
            self.assertEqual(rebuild.call_count,1)
            self.assertEqual(rebuild.call_args.args[0][:2],['nixos-rebuild','build'])
        self.assertEqual(config.read_text(),original)
        self.assertEqual(list(backups.iterdir()),[])

    def test_symlinked_user_flake(self):
        if os.geteuid() == 0:
            self.skipTest('requires a non-root user')
        with tempfile.TemporaryDirectory(dir=Path.home()) as directory:
            base = Path(directory)
            repo = base/'checkout'
            repo.mkdir()
            link = base/'nixos'
            link.symlink_to(repo, target_is_directory=True)
            config = repo/'configuration.nix'
            src = '{ ... }: {\n  imports = [ ];\n}\n'
            config.write_text(src)
            config.chmod(0o600)
            (repo/'flake.nix').touch()
            self.assertEqual(register.configuration(link/'configuration.nix'), config)
            backups = base/'backups'
            result = self.work/'generation'
            for name in ['sw/bin/start-quickintosh','sw/bin/kdeconnect-cli',
                         'sw/bin/kdeconnect-app','etc/pam.d/quickintosh-lock']:
                entry = result/name
                entry.parent.mkdir(parents=True, exist_ok=True)
                entry.touch(mode=0o755)
            def rebuild(command, cwd, **kwargs):
                if command[0] == 'nixos-rebuild':
                    self.assertEqual(command[:3], ['nixos-rebuild','build','--flake'])
                    self.assertTrue(command[3].startswith(str(repo)+'#'))
                    (Path(cwd)/'result').symlink_to(result)
                else:
                    self.assertEqual(command, ['sudo','--','/run/current-system/sw/bin/nixos-rebuild',
                                               'boot','--no-reexec','--store-path','/nix/store/test-system'])
                return subprocess.CompletedProcess(command,0,stdout='')
            with patch.object(register.subprocess,'run',side_effect=rebuild) as run, \
                 patch.object(register.subprocess,'check_output',return_value=b'--store-path --no-reexec'), \
                 patch.object(Path,'resolve',return_value=Path('/nix/store/test-system')):
                register.nixos(config, backups)
                register.nixos(config, backups)
                self.assertEqual(run.call_count,4)
            self.assertTrue(link.is_symlink())
            self.assertEqual(config.stat().st_uid, os.geteuid())
            self.assertEqual(config.stat().st_mode & 0o777,0o600)
            self.assertEqual(config.read_text().count(register.BEGIN),1)
            backup, = backups.iterdir()
            self.assertEqual(backup.read_text(),src)
            self.assertEqual(backup.stat().st_mode & 0o777,0o600)
            config.chmod(0o666)
            with self.assertRaises(ValueError):
                register.configuration(link/'configuration.nix')
            config.chmod(0o600)
            repo.chmod(0o777)
            with self.assertRaises(ValueError):
                register.configuration(link/'configuration.nix')

    def test_boot_error_shows_nix_cause_and_restores_configuration(self):
        config = self.work/'configuration.nix'
        original = '{ ... }: {\n  imports = [ ];\n}\n'
        config.write_text(original)
        (self.work/'flake.nix').touch()
        def rebuild(command, cwd, **kwargs):
            if command[:2] == ['nixos-rebuild', 'build']:
                for name in ('sw/bin/start-quickintosh', 'etc/pam.d/quickintosh-lock',
                             'sw/bin/kdeconnect-cli', 'sw/bin/kdeconnect-app'):
                    entry = Path(cwd)/'result'/name
                    entry.parent.mkdir(parents=True,exist_ok=True)
                    entry.touch(mode=0o755)
                return subprocess.CompletedProcess(command, 0)
            self.assertIn('boot',command)
            return subprocess.CompletedProcess(command, 1, stdout=(
                "error: file 'nixos-config' was not found in the Nix search path\n"
                "Command returned non-zero exit status 1.\n"))
        with patch.object(register.subprocess,'run',side_effect=rebuild), \
             patch.object(register.subprocess,'check_output',return_value=b'--store-path --sudo'), \
             self.assertRaisesRegex(RuntimeError, "boot .*nixos-config"):
            register.nixos(config, self.work/'backups')
        self.assertEqual(config.read_text(), original)

    def test_pam_conflicts_are_checked_before_writes(self):
        import pam_setup
        source = self.work/'system-auth'
        source.write_text('auth include local-policy\n')
        (self.work/'local-policy').write_text('auth required pam_deny.so\n')
        custom = self.work/'quickintosh-local-policy'
        custom.write_text('# Local policy\n')
        with self.assertRaisesRegex(ValueError, 'administrator policy'):
            pam_setup.install(self.work)
        self.assertFalse((self.work/'quickintosh-system-auth').exists())
        self.assertEqual(custom.read_text(),'# Local policy\n')
        custom.unlink()
        custom.symlink_to(source)
        with self.assertRaisesRegex(ValueError, 'symbolic link'):
            pam_setup.install(self.work)
        custom.unlink()
        pam_setup.install(self.work)
        pam_setup.install(self.work)
        self.assertTrue(custom.read_text().startswith('# Quickintosh Arch host policy'))
        self.assertEqual(pam_setup.source_policy(self.home,'system-auth',self.work),source)

    def test_kdeconnect_requires_both_binaries(self):
        for cmd in ('kdeconnect-cli','kdeconnect-app'):
            with self.assertRaisesRegex(ValueError,cmd):
                register.require_connect(self.work)
            (self.work/cmd).touch(mode=0o755)
        register.require_connect(self.work)

    def test_flatpak_after_boot(self):
        marker=self.home/'.local/state/quickintosh-arch/spotify-pending'
        with patch('spotify_setup.shutil.which',return_value=None):
            self.assertFalse(spotify_setup.ensure(self.home))
            self.assertTrue(marker.is_file())
        with patch('spotify_setup.shutil.which',return_value='/bin/flatpak'), patch('spotify_setup.subprocess.run') as run:
            run.side_effect=[subprocess.CompletedProcess([],i) for i in (1,0,0)]
            self.assertTrue(spotify_setup.ensure(self.home))
            args=run.call_args_list[1].args[0]
            self.assertIn('--user',args)
            self.assertIn(spotify_setup.REF,args)
            self.assertFalse(marker.exists())
            run.side_effect=[subprocess.CompletedProcess([],0)]
            self.assertTrue(spotify_setup.ensure(self.home))
            self.assertEqual(run.call_count,4)

    def test_defaults_are_private_and_idempotent(self):
        import shutil
        defaults=self.work/'defaults'
        defaults.mkdir()
        for file in ('island.json','shell-config.json'):
            shutil.copy(ROOT/'defaults'/file,defaults/file)
        shutil.copy(ROOT/'profiles/current-desktop/profile.json',defaults/'appearance.json')
        kitty=self.home/'.config/kitty/kitty.conf'
        kitty.parent.mkdir(parents=True)
        kitty.write_text('mine')
        private=self.home/'.config/quickintosh/kitty/kitty.conf'
        for i in range(3):
            subprocess.run([sys.executable,'-B',ROOT/'scripts/setup-defaults.py',defaults,'/test.jpg'],
                           env=dict(os.environ,HOME=str(self.home),QUICKINTOSH_ISOLATED='1'),check=True)
            self.assertEqual(kitty.read_text(),'mine')
            self.assertTrue(private.is_file())
            if i==2:
                self.assertEqual(private.read_text(),'custom')
            else:
                self.assertIn('include current-theme.conf\nglobinclude themes/noctalia.conf\n',private.read_text())
                # Simulate an older install, then an explicitly customized one.
                private.write_text(private.read_text().replace('globinclude themes/noctalia.conf\n','') if not i else 'custom')

    def test_bad_bundle(self):
        with self.assertRaisesRegex(ValueError,'quickintosh-finder'):
            standalone.validate(self.bundle,None)


if __name__=='__main__':
    unittest.main()
