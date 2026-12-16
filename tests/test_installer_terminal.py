"""Exercise the public pipe command in a PTY with no real admin or Nix commands."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
CACHE_URL = 'https://quickintosh.cachix.org'
CACHE_KEY = 'quickintosh.cachix.org-1:B04vWXj0jhmDGZ+w3MRFzVxnrEScH+x6uO9GyOlHp6A='
BUNDLE = '/nix/store/' + 'a'*32 + '-quickintosh-arch-bundle'
MESA = '/nix/store/' + 'b'*32 + '-nixGLIntel'
DROP_IN = 'extra-substituters = '+CACHE_URL+'\nextra-trusted-public-keys = '+CACHE_KEY+'\n'
sys.path.insert(0, str(ROOT/'arch'))
import standalone


class Terminal(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)

    def test_pipe_keeps_its_standard_input(self):
        source=(ROOT/'installer/install.sh.in').read_text()
        self.assertNotIn('exec </dev/tty',source)
        self.assertEqual(source.count('read -r choice </dev/tty'),1)
        self.assertEqual(source.count('read -r answer </dev/tty'),1)
        self.assertEqual(source.count('xdg-user-dirs </dev/tty'),1)

    def run_ui(self, target, locale, plain=False, broken=False, answers=b'1\nn\n', cancelled=False, nvidia=False, discord=True, delay=0.1, outputs=False, pinned_fail=False, corrupt=False, nix_conf=None):
        if not shutil.which('script'):
            self.skipTest('util-linux script required for a controlling terminal')
        tools = self.home/'bin'
        tools.mkdir()
        for program in ('stty','nproc','ln','grep','unlink','rmdir','mv','cat','bash','flock','mkdir','mktemp','sed','tr','head','tail','cut','sleep','touch','uname','install','tee'):
            (tools/program).symlink_to(shutil.which(program))
        for program in ('sudo','nixos-rebuild','python3','curl') + (('discord',) if discord else ()):
            path=tools/program
            path.write_text('#!/bin/sh\nprintf \'%s\\n\' "$*" >>"$HOME/actions"\n')
            if program=='sudo':
                # Only file writes run for real; they land in the redirected /etc/nix.
                with path.open('a') as f:
                    f.write('case "$*" in *nix-store*--realise*) exit '+str(int(pinned_fail))+' ;; *nix-store*) exit 0 ;; esac\n'
                            '[ "$1" = -n ] && shift\n[ "$1" = -- ] && shift\n'
                            'case "$1" in install|tee) exec "$@" ;; esac\n')
            path.chmod(0o700)
        if nix_conf is not None:
            (self.home/'etc/nix').mkdir(parents=True)
            for name, content in nix_conf.items():
                (self.home/'etc/nix'/name).write_text(content)
        nix=tools/'nix'
        nix.write_text('''#!/bin/sh
echo "$@" >>"$HOME/actions"
echo "verbose dependency details"
case "$*" in *"store info"*) mkdir -p "$HOME/store"; exit 0;; esac
while [ "$1" != --out-link ]; do shift; done
case "$3" in /nix/store/*) if [ "$PINNED_FAIL" = 1 ]; then echo "not substitutable"; exit 1; fi;; esac
if [ "$BROKEN" = 1 ]; then ln -s /nix/store/fake "$2"; echo "download failed"; exit 1; fi
if [ "$CORRUPT" = 1 ] && [ ! -e "$HOME/repaired" ]; then
  touch "$HOME/repaired"; echo "libexample.so: file too short"; exit 1
fi
mkdir -p "$2/runtime/bin"
cp "$HOME/bin/python3" "$2/runtime/bin/python3"
echo "copying path example"
sleep "$DELAY"
''')
        (tools/'cp').symlink_to(shutil.which('cp'))
        nix.chmod(0o700)
        (self.home/'os-release').write_text('NAME="Test OS"\nID='+target+'\n')
        source=(ROOT/'installer/install.sh.in').read_text().replace('@REVISION@','a'*40)
        source=source.replace('/proc/driver/nvidia/version', '/dev/null' if nvidia else '/nonexistent')
        source=source.replace('@BUNDLE_PATH@',BUNDLE if outputs else '').replace('@MESA_PATH@',MESA if outputs else '')
        source=source.replace('/etc/nix/','$HOME/etc/nix/')
        source=source.replace('/run/current-system/sw/bin/nix','$HOME/bin/nix')
        source=source.replace('! -d /nix/store', '! -d "$HOME/store"')
        source=source.replace('os=/etc/os-release','os=$HOME/os-release')
        source=source.replace('-d /run/systemd/system','-d "$HOME"').replace('$EUID != 0','1 != 0')
        (self.home/'install.sh').write_text(source)
        env=dict(DELAY=str(delay),HOME=str(self.home),TERM='xterm-256color',PATH=str(tools),LANG=locale,
                 BROKEN=str(int(broken)),CORRUPT=str(int(corrupt)),PINNED_FAIL=str(int(pinned_fail)),SHELL='/bin/sh')
        if plain:
            env['NO_COLOR']='1'
        result=subprocess.run([shutil.which('script'),'-qec','stty cols 24; cat "$HOME/install.sh" | bash','/dev/null'],
                              env=env,input=answers,capture_output=True,timeout=15)
        output=(result.stdout+result.stderr).decode()
        if cancelled:
            self.assertEqual(result.returncode, 20, output)
            self.assertFalse((self.home/'.local').exists())
            self.assertFalse((self.home/'actions').exists())
            return output
        self.assertEqual(result.returncode, int(broken), output)
        log, = self.home.glob('.local/share/quickintosh/builds/install.log')
        self.assertEqual(log.stat().st_mode & 0o777,0o600)
        self.assertIn('verbose dependency details',log.read_text())
        if broken:
            self.assertFalse(list(log.parent.glob('quickintosh.*')))
        return output

    def test_budget(self):
        src=(ROOT/'installer/install.sh.in').read_text().split('main()')[0]
        for cpu, ram, swap, expected in [(1,512,0,'1 1 4'), (8,4096,8192,'1 1 4'),
                                         (4,4700,0,'1 1 4'), (4,4700,8192,'1 2 6'),
                                         (8,32768,0,'2 3 16'), (64,65536,0,'4 7 16')]:
            result=subprocess.check_output(['bash','-c',src+f'\nbudget {cpu} {ram} {swap}; echo "$jobs $cores $downloads"'])
            self.assertEqual(result.decode().strip(),expected)

    def test_mesa_group(self):
        self.run_ui('arch','C',answers=b'1\ny\n',discord=False)
        actions=(self.home/'actions').read_text()
        self.assertEqual(actions.count(' build --'),2)
        for name in ['arch-mesa','ardia','discord-client']:
            self.assertIn('path = p.'+name,actions)
        self.assertIn('optimized-bundle/graphics',actions)

    def test_nvidia_uses_the_same_pure_group(self):
        self.run_ui('arch','C',answers=b'1\ny\n',nvidia=True,discord=False)
        actions=(self.home/'actions').read_text()
        self.assertNotIn('--impure',actions)
        self.assertNotIn('nixgl',actions)
        self.assertIn('path = p.arch-mesa',actions)

    def test_nvidia_downloads_the_pinned_wrapper(self):
        self.run_ui('arch','C',nvidia=True,outputs='valid')
        actions=self.actions()
        self.assertRegex(actions,r'build --max-jobs 0 --out-link \S+/graphics '+MESA+r'\n')
        self.assertNotIn('--impure',actions)

    def actions(self):
        return (self.home/'actions').read_text()

    def log(self):
        return (self.home/'.local/share/quickintosh/builds/install.log').read_text()

    def test_pinned_bundle_is_downloaded(self):
        self.run_ui('arch','C',outputs='valid')
        actions=self.actions()
        self.assertRegex(actions,r'build --max-jobs 0 --out-link \S+/bundle '+BUNDLE+r'\n')
        self.assertNotIn('#arch',actions)
        log=self.log()
        self.assertIn('cache=cachix',log)
        for number in range(1,5):
            self.assertIn(f'stage={number} seconds=',log)

    def test_welcome_promises_a_download_when_pinned(self):
        output=self.run_ui('arch','C',outputs='valid',plain=True)
        self.assertIn('Prebuilt binaries · no compilation',output)
        self.assertNotIn('may take hours',output)

    def test_welcome_promises_a_download_in_portuguese(self):
        output=self.run_ui('arch','pt_BR.UTF-8',outputs='valid',plain=True)
        self.assertIn('Binários prontos · sem compilação',output)

    def test_welcome_warns_about_building_when_unpinned(self):
        output=self.run_ui('arch','C',plain=True)
        self.assertIn('The first build may take hours.',output)
        self.assertNotIn('Prebuilt binaries',output)

    def test_pinned_failure_falls_back_to_source(self):
        self.run_ui('arch','C',outputs='valid',pinned_fail=True)
        actions=self.actions()
        self.assertIn(BUNDLE,actions)
        self.assertLess(actions.index(BUNDLE),actions.index('#arch\n'))
        self.assertIn('#arch-mesa',actions)
        self.assertIn('cache=fallback',self.log())

    def test_unpinned_builds_from_the_flake(self):
        self.run_ui('arch','C')
        self.assertIn('#arch\n',self.actions())
        self.assertNotIn('--max-jobs 0',self.actions())
        self.assertIn('cache=disabled',self.log())

    def test_arch_trusts_the_cache(self):
        self.run_ui('arch','C',nix_conf={'nix.conf':'build-users-group = nixbld'})
        conf=self.home/'etc/nix'
        self.assertEqual((conf/'quickintosh.conf').read_text(),DROP_IN)
        self.assertEqual((conf/'nix.conf').read_text(),'build-users-group = nixbld\n!include quickintosh.conf\n')
        actions=self.actions()
        self.assertIn('systemctl try-restart nix-daemon.service',actions)
        self.assertLess(actions.index('enable --now nix-daemon.socket'),actions.index('try-restart'))

    def test_cache_configuration_is_idempotent(self):
        main='build-users-group = nixbld\n!include quickintosh.conf\n'
        self.run_ui('arch','C',nix_conf={'nix.conf':main,'quickintosh.conf':DROP_IN})
        self.assertEqual((self.home/'etc/nix/nix.conf').read_text(),main)
        actions=self.actions()
        self.assertNotIn('try-restart',actions)
        self.assertNotIn('tee',actions)
        self.assertNotIn('install -D',actions)

    def test_pinned_mesa_alone(self):
        self.run_ui('arch','C',outputs='valid')
        actions=self.actions()
        self.assertRegex(actions,r'build --max-jobs 0 --out-link \S+/graphics '+MESA+r'\n')
        self.assertNotIn('arch-mesa',actions)

    def test_pinned_mesa_skipped_in_a_group(self):
        self.run_ui('arch','C',outputs='valid',discord=False)
        actions=self.actions()
        self.assertNotIn(MESA,actions)
        self.assertIn('path = p.arch-mesa',actions)
        self.assertIn('linkFarm',actions)

    def test_nixos_realises_as_root_first(self):
        self.run_ui('nixos','C',outputs='valid')
        actions=self.actions()
        realise=next(line for line in actions.splitlines() if 'nix-store --realise' in line)
        self.assertTrue(realise.startswith('-n -- '),realise)
        self.assertIn(BUNDLE,realise)
        for option in ('--option require-sigs true','--option extra-substituters '+CACHE_URL,
                       '--option extra-trusted-public-keys '+CACHE_KEY,'--max-jobs 0'):
            self.assertIn(option,realise)
        self.assertLess(actions.index('nix-store --realise'),actions.index('build --max-jobs 0'))
        self.assertNotIn('#arch',actions)
        self.assertIn('cache=cachix',self.log())
        self.assertFalse((self.home/'etc/nix/quickintosh.conf').exists())

    def test_nixos_falls_back(self):
        self.run_ui('nixos','C',outputs='valid',pinned_fail=True)
        self.assertIn('#arch\n',self.actions())
        self.assertIn('cache=fallback',self.log())

    def test_corrupt_store_is_repaired_once(self):
        out=self.run_ui('arch','C',corrupt=True)
        self.assertIn('Repairing the Nix store and retrying',out)
        actions=(self.home/'actions').read_text()
        self.assertEqual(actions.count('nix-store --verify --check-contents --repair'),1)
        self.assertIn('[store-repair]',(self.home/'.local/share/quickintosh/builds/install.log').read_text())

    def test_narrow_plain_timer(self):
        out=self.run_ui('nixos','C',plain=True,delay=1.3)
        self.assertNotIn('\x1b',out)
        self.assertIn('\r00:00:01  Downloading',out)
        self.assertIn('Total time',out)
        self.assertEqual(out.count('Duration'),4)
        for line in out.split('\r'):
            if line.startswith('00:'):
                self.assertLess(len(line),24)

    def test_colored_arch(self):
        out=self.run_ui('arch','pt_BR.UTF-8')
        self.assertIn('\x1b[1;36m',out)
        self.assertIn('Quickintosh instalado',out)
        self.assertIn('Ambiente gráfico',out)
        self.assertNotIn('verbose dependency details',out)
        actions=(self.home/'actions').read_text()
        self.assertIn('pacman -Syu --needed',actions)
        self.assertLess(actions.index('store info'),actions.index(' build --'))
        self.assertNotIn('--noconfirm',(self.home/'actions').read_text())

        self.assertNotIn('#ardia',(self.home/'actions').read_text())

    def test_enter_cancels_before_writes(self):
        out=self.run_ui('arch','pt_BR.UTF-8',answers=b'\n',cancelled=True)
        self.assertIn('Instalação cancelada',out)
        self.assertNotIn('1/4',out)

        self.assertNotIn('Ardia',out)

    def test_cancel_never_offers_ardia(self):
        out=self.run_ui('nixos','C',answers=b'0\n',cancelled=True)
        self.assertIn('Install Quickintosh',out)
        self.assertNotIn('Ardia',out)

    def test_skip_optional_browser_with_enter(self):
        out=self.run_ui('arch','C',answers=b'1\n\n')
        self.assertIn('Also install Ardia Browser? [y/N]',out)
        self.assertNotIn('Page corner plugin included',out)
        self.assertIn('Quickintosh installed',out)
        self.assertNotIn('#ardia',(self.home/'actions').read_text())

    def test_explicit_ardia(self):
        out=self.run_ui('nixos','pt_BR.UTF-8',answers=b'2\n1\n9\nsim\n')
        self.assertIn('Digite 1 ou 0',out)
        self.assertIn('Responda sim ou não',out)
        self.assertLess(out.index('Escolha uma opção'),out.index('Ardia'))
        self.assertLess(out.index('Instalar também o Ardia Browser?'),out.index('1/4'))
        self.assertEqual((self.home/'actions').read_text().count('#ardia'),1)
        self.assertIn('Plugin de cantos incluído',out)

    def test_ardia_requires_bundled_contour(self):
        bundle=Path('/nix/store/test')
        with patch.object(standalone,'HERE',bundle/'arch'), patch.object(standalone,'validate'), \
             patch('os.geteuid',return_value=1000), patch.object(Path,'resolve',return_value=bundle), \
             patch.dict(os.environ,{'QUICKINTOSH_INSTALL_LANG':'en','QUICKINTOSH_ARDIA_PACKAGE':'/nix/store/test-ardia'}):
            with self.assertRaisesRegex(ValueError,'Ardia corner plugin'):
                standalone.main('nixos',bundle)

    def test_plain_nixos(self):
        out=self.run_ui('nixos','es_ES.UTF-8',plain=True)
        self.assertNotIn('\x1b',out)
        self.assertIn('Reinicia',out)
        self.assertRegex((self.home/'actions').read_text(),r'--max-jobs [1-4] --cores [1-9]\d*')
        for step in range(1,5):
            self.assertEqual(out.count(str(step)+'/4'),1)

    def test_failure(self):
        out=self.run_ui('arch','C',broken=True)
        self.assertIn('download failed',out)
        self.assertIn('2/4  Desktop (exit 1)',out)
        self.assertIn('install.log',out)
        self.assertNotIn('Quickintosh installed',out)
        self.assertNotIn('4/4',out)

    def test_confirmation_on_terminal_even_when_stdout_is_logged(self):
        bundle=Path("/nix/store/test")
        stdout,stderr=StringIO(),StringIO()
        with patch.object(standalone,'HERE',bundle/'arch'), patch.object(standalone,'validate'), \
             patch.object(standalone,'Activation') as activation, patch('os.geteuid',return_value=1000), \
             patch.object(Path,'resolve',return_value=bundle), \
             patch.dict(os.environ,{'QUICKINTOSH_INSTALL_LANG':'pt','QUICKINTOSH_DISCORD_PACKAGE':'','QUICKINTOSH_ARDIA_PACKAGE':''}), \
             patch('sys.stdin',StringIO('\n')), redirect_stdout(stdout), redirect_stderr(stderr):
            with self.assertRaises(SystemExit) as cancelled:
                standalone.main('nixos',bundle)
        self.assertEqual(cancelled.exception.code,20)
        self.assertEqual(stderr.getvalue().count('[s/N]'),1)
        self.assertNotIn('[s/N]',stdout.getvalue())
        activation.return_value.activate.assert_not_called()


if __name__=='__main__':
    unittest.main()
