"""Exercise the public pipe command in a PTY. The real engine runs; admin, Nix and package tools only record."""
from contextlib import redirect_stderr, redirect_stdout
import hashlib
from io import StringIO
import json
import os
from pathlib import Path
import shutil
import socket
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
FAKE_NIX_INSTALLER = b'#!/bin/sh\necho "nix-installer $*" >>"$HOME/actions"\n' \
                     b'exec "$REAL_PYTHON" -c "import socket,sys; socket.socket(socket.AF_UNIX).bind(sys.argv[1])" "$HOME/daemon.sock"\n'
sys.path.insert(0, str(ROOT/'arch'))
import standalone

TOOLS = ('stty', 'nproc', 'ln', 'grep', 'unlink', 'rmdir', 'mv', 'cat', 'bash', 'flock', 'mkdir', 'mktemp', 'sed', 'tr', 'head',
         'tail', 'cut', 'sleep', 'touch', 'uname', 'install', 'tee', 'rm', 'readlink', 'realpath', 'date', 'sha256sum', 'chmod',
         'cp', 'env', 'kill', 'dirname', 'basename', 'id')


class Terminal(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)

    def test_pipe_keeps_its_standard_input(self):
        source = (ROOT/'installer/install.sh.in').read_text()
        self.assertNotIn('exec </dev/tty', source)
        self.assertNotIn('pacman', source)  # packages belong to the journaled engine

    def run_ui(self, target, locale, answers=b'1\n', from_file=False, config=None, cancelled=False, plain=False, broken=False, discord=True,
               delay=0.1, outputs=False, pinned_fail=False, corrupt=False, offline_once=False, fresh_nix=False, bad_checksum=False,
               engine_fail='', args=(), code=None):
        if not shutil.which('script'):
            self.skipTest('util-linux script required for a controlling terminal')
        home, tools = self.home, self.home/'bin'
        tools.mkdir()
        for program in TOOLS:
            (tools/program).symlink_to(shutil.which(program))
        python = shutil.which('python3')
        for program in ('nixos-rebuild', 'curl') + (('discord',) if discord else ()):
            path = tools/program
            path.write_text('#!/bin/sh\nprintf \'%s\\n\' "$*" >>"$HOME/actions"\n' + (
                # curl: write the pinned Nix installer where -o points
                'while [ $# -gt 0 ]; do [ "$1" = -o ] && { printf \'%s\' "$FAKE_TOOL" >"$2"; }; shift; done\n'
                if program == 'curl' else ''))
            path.chmod(0o700)
        (tools/'sudo').write_text(f'''#!/bin/sh
printf '%s\\n' "$*" >>"$HOME/actions"
[ -t 0 ] && printf 'terminal input: %s\\n' "$*" >>"$HOME/actions"
[ "$1" = -n ] && shift
[ "$1" = -- ] && shift
case "$1" in
  true|-v) exit 0 ;;
  test) exit 1 ;;
  install|tee|mkdir|rm) exec "$@" ;;
  env) case "$*" in *apply.py*) for word in "$@"; do case "$word" in {engine_fail or '__none__'}) exit 1 ;; esac; done; exit 0 ;; esac ;;
esac
case "$*" in *nix-store*--realise*) exit {int(pinned_fail)} ;; *nix-store*) exit 0 ;; esac
case "$1" in "$HOME"/*|/tmp/*) exec "$@" ;; esac
exit 0
''')
        (tools/'sudo').chmod(0o700)
        nix = tools/'nix'
        nix.write_text('''#!/bin/sh
echo "$@" >>"$HOME/actions"
echo "verbose dependency details"
while [ "$1" != --out-link ]; do shift; done
case "$3" in /nix/store/*) if [ "$PINNED_FAIL" = 1 ]; then echo "not substitutable"; exit 1; fi;; esac
if [ "$BROKEN" = 1 ]; then ln -s /nix/store/fake "$2"; echo "download failed"; exit 1; fi
if [ "$OFFLINE_ONCE" = 1 ] && [ ! -e "$HOME/was-offline" ]; then
  touch "$HOME/was-offline"
  echo "error: unable to download 'https://cache.nixos.org/x.narinfo': Timeout was reached (28) Connection timed out"
  echo "substituter 'https://cache.nixos.org' is temporarily disabled because of this error we received before"; exit 1
fi
if [ "$CORRUPT" = 1 ] && [ ! -e "$HOME/repaired" ]; then
  touch "$HOME/repaired"; echo "libexample.so: file too short"; exit 1
fi
mkdir -p "$2/runtime/bin"
cp "$HOME/bin/bundle-python" "$2/runtime/bin/python3"
echo "copying path example"
sleep "$DELAY"
''')
        nix.chmod(0o700)
        (tools/'bundle-python').write_text('#!/bin/sh\nprintf \'bundle-python %s\\n\' "$*" >>"$HOME/actions"\n')
        (tools/'bundle-python').chmod(0o700)
        if not fresh_nix:
            socket.socket(socket.AF_UNIX).bind(str(home/'daemon.sock'))
        # The setup package: the real engine, a Python that records instead of running the desktop activation.
        setup = home/'setup'
        (setup/'bin').mkdir(parents=True)
        shutil.copytree(ROOT/'installer/engine', setup/'engine')
        shutil.copytree(ROOT/'arch', setup/'arch')
        (setup/'bin/python3').write_text(f'''#!/bin/sh
case "$*" in *standalone.py*) printf 'standalone %s\\n' "$*" >>"$HOME/actions"; exit 0 ;; esac
exec {python} "$@"
''')
        (setup/'bin/python3').chmod(0o755)
        (home/'os-release').write_text('NAME="Test OS"\nID='+target+'\n')
        source = (ROOT/'installer/install.sh.in').read_text().replace('@REVISION@', 'a'*40).replace('@SETUP_PATH@', '')
        source = source.replace('@BUNDLE_PATH@', BUNDLE if outputs else '').replace('@MESA_PATH@', MESA if outputs else '')
        checksum = hashlib.sha256(FAKE_NIX_INSTALLER).hexdigest() if not bad_checksum else '0'*64
        source = source.replace(source.split('nix_installer_sha256=')[1].split('\n')[0], checksum)
        for old, new in (('/run/current-system/sw/bin/nix', '$HOME/bin/nix'), ('/nix/var/nix/profiles/default/bin/nix', '$HOME/bin/nix'),
                         ('/nix/var/nix/daemon-socket/socket', '$HOME/daemon.sock'), ('! -e /nix ]]', '! -e $HOME/nix ]]'),
                         ('/var/lib/quickintosh', '$HOME/var/lib/quickintosh'), ('/nix/nix-installer', '$HOME/nix/nix-installer'),
                         ('os=/etc/os-release', 'os=$HOME/os-release'), ('/run/ostree-booted', '$HOME/ostree-booted'),
                         ('-d /run/systemd/system', '-d "$HOME"'), ('$EUID != 0', '1 != 0')):
            source = source.replace(old, new)
        (home/'install.sh').write_text(source)
        command = 'stty cols 24; ' + ('bash "$HOME/install.sh"' if from_file else 'cat "$HOME/install.sh" | bash -s --')
        if config is not None:
            (home/'answers.json').write_text(json.dumps(config))
            command += ' --config "$HOME/answers.json"'
        command += ''.join(' '+a for a in args)
        env = dict(DELAY=str(delay), HOME=str(home), TERM='xterm-256color', PATH=str(tools), LANG=locale, USER='tester',
                   BROKEN=str(int(broken)), CORRUPT=str(int(corrupt)), OFFLINE_ONCE=str(int(offline_once)), PINNED_FAIL=str(int(pinned_fail)), SHELL='/bin/sh',
                   QUICKINTOSH_SETUP=str(setup), FAKE_TOOL=FAKE_NIX_INSTALLER.decode(), REAL_PYTHON=python)
        if plain:
            env['NO_COLOR'] = '1'
        result = subprocess.run([shutil.which('script'), '-qec', command, '/dev/null'],
                                env=env, input=answers, capture_output=True, timeout=30)
        output = (result.stdout+result.stderr).decode()
        if cancelled:
            self.assertEqual(result.returncode, 20, output)
            self.assertFalse((home/'.local').exists(), output)
            return output
        self.assertEqual(result.returncode, int(broken) if code is None else code, output)
        return output

    def actions(self):
        return (self.home/'actions').read_text()

    def log(self):
        return (self.home/'.local/share/quickintosh/builds/install.log').read_text()

    def engine_calls(self):
        return [line.split('apply.py ')[1].split()[0] for line in self.actions().splitlines() if 'apply.py ' in line and 'env ' in line]

    def test_budget(self):
        src = (ROOT/'installer/install.sh.in').read_text().split('\nmain()')[0]
        for cpu, ram, swap, expected in [(1, 512, 0, '1 1 4'), (8, 4096, 8192, '1 1 4'),
                                         (4, 4700, 0, '1 1 4'), (4, 4700, 8192, '1 2 6'),
                                         (8, 32768, 0, '2 3 16'), (64, 65536, 0, '4 7 16')]:
            result = subprocess.check_output(['bash', '-c', src+f'\nbudget {cpu} {ram} {swap}; echo "$jobs $cores $downloads"'])
            self.assertEqual(result.decode().strip(), expected)

    # --- Arch, Fedora, Ubuntu, Mint ------------------------------------------------------------------

    def test_every_family_runs_the_same_journaled_flow(self):
        for target in ('arch', 'fedora', 'ubuntu', 'linuxmint', 'endeavouros'):
            with self.subTest(target):
                self.setUp()
                out = self.run_ui(target, 'C', config={'desktop': 'default'}, plain=True)
                self.assertIn('Quickintosh installed successfully', out)
                self.assertEqual(self.engine_calls(), ['system', 'register'])
                for step in range(1, 6):
                    self.assertEqual(out.count(f'{step}/5'), 1, out)
                log = self.log()
                self.assertEqual(log.count('stage='), 5)
                self.assertIn('verbose dependency details', log)
                self.assertEqual((self.home/'.local/share/quickintosh/builds/install.log').stat().st_mode & 0o777, 0o600)
                self.assertTrue((self.home/'.local/state/quickintosh-install/before.json').exists())
                self.assertTrue((self.home/'.local/share/quickintosh/setup').is_symlink())

    def test_one_password_prompt_with_a_keepalive(self):
        self.run_ui('arch', 'C', config={})
        actions = self.actions().splitlines()
        self.assertEqual(actions[0], '-n true')
        self.assertFalse([a for a in actions if a.startswith('-- ') or a == '-v'])  # never an interactive sudo later

    def test_root_commands_never_get_the_terminal(self):
        # sudo-rs runs them on a pseudo-terminal of its own; apt takes that over and is stopped (Mint 27 hung there).
        self.run_ui('arch', 'C', config={}, from_file=True)
        actions = self.actions().splitlines()
        self.assertIn('-n -- env', ' '.join(actions))
        self.assertEqual([a for a in actions if a.startswith('terminal input: -n --')], [])

    def test_settings_come_before_any_system_change(self):
        self.run_ui('fedora', 'C', config={})
        actions = self.actions()
        self.assertLess(actions.index('apply.py system'), actions.index(' build '))
        self.assertLess(actions.index('apply.py system'), actions.index('standalone'))
        self.assertLess(actions.index('standalone'), actions.index('apply.py register'))

    def test_existing_nix_is_reused(self):
        out = self.run_ui('arch', 'C', config={}, plain=True)
        self.assertIn('Using the Nix already installed.', out)
        self.assertNotIn('nix-installer', self.actions())
        self.assertFalse((self.home/'var/lib/quickintosh/receipt.json').exists())  # the fake engine wrote nothing

    def test_fresh_nix_is_verified_and_journaled_first(self):
        self.run_ui('ubuntu', 'C', config={}, fresh_nix=True)
        actions = self.actions()
        self.assertIn('nix-installer install linux --no-confirm --no-modify-profile', actions)
        self.assertIn('extra-substituters = '+CACHE_URL, actions)
        self.assertLess(actions.index('install -Dm600 /dev/stdin'), actions.index('nix-installer install'))
        receipt = json.loads((self.home/'var/lib/quickintosh/receipt.json').read_text())
        self.assertEqual(receipt['entries'][0]['kind'], 'nix-installer')

    def test_wrong_nix_checksum_installs_nothing(self):
        out = self.run_ui('arch', 'C', config={}, fresh_nix=True, bad_checksum=True, plain=True, code=1)
        self.assertIn('does not match the pinned checksum', out)
        self.assertNotIn('install linux', self.actions())
        self.assertFalse((self.home/'var/lib/quickintosh').exists())

    def test_terminal_settings_then_install(self):
        # menu, mode 1 (main desktop), autologin no, five apps by default, install yes
        out = self.run_ui('arch', 'C', answers=b'1\n1\n2\n\n\n\n\n\n1\n', plain=True)
        self.assertIn('How should Quickintosh fit in?', out)
        self.assertIn('What will happen', out)
        self.assertIn('Quickintosh installed successfully', out)
        self.assertEqual(self.engine_calls(), ['system', 'register'])

    def test_cancel_in_settings_removes_what_setup_added(self):
        out = self.run_ui('arch', 'pt_BR.UTF-8', answers=b'1\n\n\n\n\n\n\n\n2\n', cancelled=True, plain=True)
        self.assertIn('Instalação cancelada', out)
        self.assertEqual(self.engine_calls(), [])
        self.assertNotIn(' build ', self.actions())

    def test_cancel_after_fresh_nix_uninstalls_it(self):
        out = self.run_ui('arch', 'C', answers=b'1\n\n\n\n\n\n\n\n2\n', fresh_nix=True, cancelled=True, plain=True)
        self.assertIn('Removing Nix', out)
        self.assertEqual(self.engine_calls(), ['uninstall'])

    def test_enter_cancels_before_writes(self):
        out = self.run_ui('arch', 'pt_BR.UTF-8', answers=b'\n', cancelled=True)
        self.assertIn('Instalação cancelada', out)
        self.assertNotIn('1/5', out)
        self.assertFalse((self.home/'actions').exists())

    def test_wrong_menu_answer_asks_again(self):
        out = self.run_ui('arch', 'pt_BR.UTF-8', answers=b'7\n1\n', config={}, plain=True)
        self.assertIn('Digite 1 ou 0', out)
        self.assertIn('Quickintosh instalado com sucesso', out)

    def test_yes_skips_the_menu(self):
        out = self.run_ui('fedora', 'C', answers=b'', config={}, args=('--yes',), plain=True)
        self.assertNotIn('Choose an option', out)
        self.assertIn('Quickintosh installed successfully', out)

    def test_unknown_option_is_refused(self):
        out = self.run_ui('arch', 'C', answers=b'', args=('--frobnicate',), plain=True, code=1)
        self.assertIn('Unknown option --frobnicate', out)

    def test_answers_asking_for_an_impossible_removal_change_nothing(self):
        # Detection runs on the test machine; no desktop called "nosuchdesktop" is ever removable there.
        out = self.run_ui('ubuntu', 'C', config={'desktop': 'replace', 'remove': ['nosuchdesktop']}, plain=True, code=1)
        self.assertIn('cannot remove: nosuchdesktop', out)
        self.assertIn('Setup failed. Nothing was changed.', out)
        self.assertEqual(self.engine_calls(), [])
        self.assertNotIn(' build ', self.actions())

    def test_failed_engine_step_stops_the_install(self):
        out = self.run_ui('arch', 'C', config={}, engine_fail='system', plain=True, code=1)
        self.assertIn('Could not install the system packages.', out)
        self.assertNotIn(' build ', self.actions())

    def test_mesa_and_extras_in_one_group(self):
        self.run_ui('arch', 'C', config={'apps': {'ardia': True}}, discord=False)
        actions = self.actions()
        self.assertEqual(actions.count(' build --'), 2)
        for name in ('arch-mesa', 'ardia', 'discord-client'):
            self.assertIn('path = p.'+name, actions)

    def test_unwanted_apps_are_not_built(self):
        self.run_ui('arch', 'C', config={'apps': {'ardia': False, 'discord': False, 'spotify': False}}, discord=False)
        actions = self.actions()
        self.assertNotIn('ardia', actions)
        self.assertNotIn('discord-client', actions)
        self.assertIn('#arch-mesa', actions)

    def test_discord_already_installed_is_not_built(self):
        self.run_ui('arch', 'C', config={})
        self.assertNotIn('discord-client', self.actions())

    def test_pinned_bundle_and_mesa_are_downloaded(self):
        self.run_ui('arch', 'C', config={}, outputs=True)
        actions = self.actions()
        self.assertRegex(actions, r'build --max-jobs 0 --out-link \S+/bundle '+BUNDLE+r'\n')
        self.assertRegex(actions, r'build --max-jobs 0 --out-link \S+/graphics '+MESA+r'\n')
        self.assertNotIn('#arch', actions)
        self.assertIn('cache=cachix', self.log())

    def test_welcome_promises_a_download_when_pinned(self):
        output = self.run_ui('arch', 'C', answers=b'0\n', outputs=True, plain=True, cancelled=True)
        self.assertIn('Prebuilt binaries · no compilation', output)
        self.assertNotIn('may take hours', output)

    def test_welcome_warns_about_building_when_unpinned(self):
        output = self.run_ui('arch', 'es_ES.UTF-8', answers=b'0\n', plain=True, cancelled=True)
        self.assertIn('La primera compilación puede tardar horas.', output)

    def test_pinned_failure_falls_back_to_source(self):
        self.run_ui('arch', 'C', config={}, outputs=True, pinned_fail=True)
        actions = self.actions()
        self.assertLess(actions.index(BUNDLE), actions.index('#arch\n'))
        self.assertIn('cache=fallback', self.log())

    def test_corrupt_store_is_repaired_once(self):
        out = self.run_ui('arch', 'C', config={}, corrupt=True)
        self.assertIn('Repairing the Nix store and retrying', out)
        self.assertEqual(self.actions().count('nix-store --verify --check-contents --repair'), 1)
        self.assertIn('[store-repair]', self.log())

    def test_a_dropped_connection_is_tried_again(self):
        # Nix turns a binary cache off for the rest of a command after one timeout and then builds everything from
        # source (seen in CI: a compiler build that failed). A new command asks the cache again.
        out = self.run_ui('arch', 'C', config={}, offline_once=True)
        self.assertIn('The connection dropped; trying again', out)
        self.assertNotIn('Could not prepare', out)
        self.assertIn('[network-retry]', self.log())

    def test_failure(self):
        out = self.run_ui('arch', 'C', config={}, broken=True, plain=True)
        self.assertIn('download failed', out)
        self.assertIn('3/5  Desktop (exit 1)', out)
        self.assertIn('install.log', out)
        self.assertNotIn('Quickintosh installed', out)

    def test_colored_portuguese(self):
        out = self.run_ui('fedora', 'pt_BR.UTF-8', config={})
        self.assertIn('\x1b[1;36m', out)
        self.assertIn('Quickintosh instalado', out)
        self.assertIn('Ambiente gráfico', out)
        self.assertNotIn('verbose dependency details', out)

    def test_immutable_systems_are_refused(self):
        (self.home/'ostree-booted').touch()
        out = self.run_ui('fedora', 'C', answers=b'', plain=True, code=1)
        self.assertIn('Immutable systems', out)

    def test_unsupported_system_is_refused(self):
        out = self.run_ui('gentoo', 'C', answers=b'', plain=True, code=1)
        self.assertIn('Supported systems are Arch, Fedora, Ubuntu, Mint', out)

    def test_uninstall_without_an_installation(self):
        out = self.run_ui('arch', 'C', answers=b'', args=('--uninstall',), plain=True, code=1)
        self.assertIn('Quickintosh is not installed.', out)

    # --- NixOS keeps its own flow --------------------------------------------------------------------

    def test_nixos_realises_as_root_first(self):
        self.run_ui('nixos', 'C', answers=b'1\nn\n', outputs=True)
        actions = self.actions()
        realise = next(line for line in actions.splitlines() if 'nix-store --realise' in line)
        self.assertTrue(realise.startswith('-n -- '), realise)
        for option in ('--option require-sigs true', '--option extra-substituters '+CACHE_URL,
                       '--option extra-trusted-public-keys '+CACHE_KEY, '--max-jobs 0'):
            self.assertIn(option, realise)
        self.assertLess(actions.index('nix-store --realise'), actions.index('build --max-jobs 0'))
        self.assertNotIn('#arch', actions)

    def test_nixos_falls_back(self):
        self.run_ui('nixos', 'C', answers=b'1\nn\n', outputs=True, pinned_fail=True)
        self.assertIn('#arch\n', self.actions())

    def test_narrow_plain_timer(self):
        out = self.run_ui('nixos', 'C', answers=b'1\nn\n', plain=True, delay=1.3)
        self.assertNotIn('\x1b', out)
        self.assertIn('\r00:00:01  Downloading', out)
        self.assertIn('Total time', out)
        self.assertEqual(out.count('Duration'), 4)
        for line in out.split('\r'):
            if line.startswith('00:'):
                self.assertLess(len(line), 24)

    def test_explicit_ardia_on_nixos(self):
        out = self.run_ui('nixos', 'pt_BR.UTF-8', answers=b'2\n1\n9\nsim\n')
        self.assertIn('Digite 1 ou 0', out)
        self.assertIn('Responda sim ou não', out)
        self.assertLess(out.index('Instalar também o Ardia Browser?'), out.index('1/4'))
        self.assertEqual(self.actions().count('#ardia'), 1)

    def test_cancel_never_offers_ardia(self):
        out = self.run_ui('nixos', 'C', answers=b'0\n', cancelled=True)
        self.assertNotIn('Ardia', out)

    # --- standalone.py -------------------------------------------------------------------------------

    def test_ardia_requires_bundled_contour(self):
        bundle = Path('/nix/store/test')
        with patch.object(standalone, 'HERE', bundle/'arch'), patch.object(standalone, 'validate'), \
             patch('os.geteuid', return_value=1000), patch.object(Path, 'resolve', return_value=bundle), \
             patch.dict(os.environ, {'QUICKINTOSH_INSTALL_LANG': 'en', 'QUICKINTOSH_ARDIA_PACKAGE': '/nix/store/test-ardia'}):
            with self.assertRaisesRegex(ValueError, 'Ardia corner plugin'):
                standalone.main('nixos', bundle)

    def test_confirmation_on_terminal_even_when_stdout_is_logged(self):
        bundle = Path("/nix/store/test")
        stdout, stderr = StringIO(), StringIO()
        with patch.object(standalone, 'HERE', bundle/'arch'), patch.object(standalone, 'validate'), \
             patch.object(standalone, 'Activation') as activation, patch('os.geteuid', return_value=1000), \
             patch.object(Path, 'resolve', return_value=bundle), \
             patch.dict(os.environ, {'QUICKINTOSH_INSTALL_LANG': 'pt', 'QUICKINTOSH_DISCORD_PACKAGE': '', 'QUICKINTOSH_ARDIA_PACKAGE': ''}), \
             patch('sys.stdin', StringIO('\n')), redirect_stdout(stdout), redirect_stderr(stderr):
            with self.assertRaises(SystemExit) as cancelled:
                standalone.main('nixos', bundle)
        self.assertEqual(cancelled.exception.code, 20)
        self.assertEqual(stderr.getvalue().count('[s/N]'), 1)
        self.assertNotIn('[s/N]', stdout.getvalue())
        activation.return_value.activate.assert_not_called()



class Bootstrap(unittest.TestCase):
    """The site's install.sh runs the latest verified release with the same options."""
    def run_bootstrap(self, served, *args):
        with tempfile.TemporaryDirectory() as tmp:
            tools = Path(tmp)/'bin'
            tools.mkdir()
            for program in ('bash', 'cat'):
                (tools/program).symlink_to(shutil.which(program))
            (Path(tmp)/'served').write_text(served)
            (tools/'curl').write_text('#!/bin/sh\nprintf "%s\\n" "$*" >"$HOME/curl-args"\n'
                                      '[ -s "$HOME/served" ] || exit 22\ncat "$HOME/served"\n')
            (tools/'curl').chmod(0o755)
            result = subprocess.run(['bash', str(ROOT/'installer/bootstrap.sh'), *args], capture_output=True, text=True,
                                    env={'PATH': str(tools), 'HOME': tmp}, timeout=10)
            curl = (Path(tmp)/'curl-args').read_text() if (Path(tmp)/'curl-args').exists() else ''
            return result, curl

    def test_runs_the_latest_release_with_the_options(self):
        result, curl = self.run_bootstrap('#!/usr/bin/env bash\necho "ran $0 with $*"\n', '--uninstall', '--yes')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, 'ran install.sh with --uninstall --yes\n')
        self.assertIn('https://github.com/Quickintosh/quickintosh/releases/latest/download/install.sh', curl)
        self.assertIn("--proto =https", curl)

    def test_download_failures_and_non_scripts_stop_cleanly(self):
        result, _ = self.run_bootstrap('')
        self.assertEqual(result.returncode, 1)
        self.assertIn('Cannot download the Quickintosh installer', result.stderr)
        result, _ = self.run_bootstrap('<html>rate limited</html>')
        self.assertEqual(result.returncode, 1)
        self.assertIn('not a script', result.stderr)

    def test_releases_are_pinned_scripts_that_the_bootstrap_accepts(self):
        self.assertTrue((ROOT/'installer/install.sh.in').read_text().startswith('#!/usr/bin/env bash\n'))


if __name__ == '__main__':
    unittest.main()
