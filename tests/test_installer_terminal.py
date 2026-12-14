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
sys.path.insert(0, str(ROOT/'arch'))
import standalone


class Terminal(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)

    def run_ui(self, target, locale, plain=False, broken=False, answers=b'1\nn\n', cancelled=False):
        if not shutil.which('script'):
            self.skipTest('util-linux script required for a controlling terminal')
        tools = self.home/'bin'
        tools.mkdir()
        for program in ('ln','grep','unlink','rmdir','mv','cat','bash','flock','mkdir','mktemp','sed','tr','head','tail','cut','sleep','uname'):
            (tools/program).symlink_to(shutil.which(program))
        for program in ('sudo','nixos-rebuild','discord'):
            path=tools/program
            path.write_text('#!/bin/sh\necho "$@" >>"$HOME/actions"\n')
            path.chmod(0o700)
        nix=tools/'nix'
        nix.write_text('''#!/bin/sh
echo "$@" >>"$HOME/actions"
echo "verbose dependency details"
while [ "$1" != --out-link ]; do shift; done
if [ "$BROKEN" = 1 ]; then ln -s /nix/store/fake "$2"; echo "download failed"; exit 1; fi
mkdir -p "$2/runtime/bin"
cp "$HOME/bin/discord" "$2/runtime/bin/python3"
sleep 0.1
''')
        (tools/'cp').symlink_to(shutil.which('cp'))
        nix.chmod(0o700)
        (self.home/'os-release').write_text('NAME="Test OS"\nID='+target+'\n')
        source=(ROOT/'installer/install.sh.in').read_text().replace('@REVISION@','a'*40)
        source=source.replace('/run/current-system/sw/bin/nix','$HOME/bin/nix')
        source=source.replace('os=/etc/os-release','os=$HOME/os-release')
        source=source.replace('-d /run/systemd/system','-d "$HOME"').replace('$EUID != 0','1 != 0')
        (self.home/'install.sh').write_text(source)
        env=dict(HOME=str(self.home),TERM='xterm-256color',PATH=str(tools),LANG=locale,BROKEN=str(int(broken)),SHELL='/bin/sh')
        if plain:
            env['NO_COLOR']='1'
        result=subprocess.run([shutil.which('script'),'-qec','cat "$HOME/install.sh" | bash','/dev/null'],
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

    def test_colored_arch(self):
        out=self.run_ui('arch','pt_BR.UTF-8')
        self.assertIn('\x1b[1;36m',out)
        self.assertIn('Quickintosh instalado',out)
        self.assertIn('Ambiente gráfico',out)
        self.assertNotIn('verbose dependency details',out)
        self.assertIn('pacman -Syu --needed',(self.home/'actions').read_text())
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
        self.assertIn('Quickintosh installed',out)
        self.assertNotIn('#ardia',(self.home/'actions').read_text())

    def test_explicit_ardia(self):
        out=self.run_ui('nixos','pt_BR.UTF-8',answers=b'2\n1\n9\nsim\n')
        self.assertIn('Digite 1 ou 0',out)
        self.assertIn('Responda sim ou não',out)
        self.assertLess(out.index('Escolha uma opção'),out.index('Ardia'))
        self.assertLess(out.index('Instalar também o Ardia Browser?'),out.index('1/4'))
        self.assertEqual((self.home/'actions').read_text().count('#ardia'),1)

    def test_plain_nixos(self):
        out=self.run_ui('nixos','es_ES.UTF-8',plain=True)
        self.assertNotIn('\x1b',out)
        self.assertIn('Reinicia',out)
        self.assertIn('--max-jobs 1 --cores 2',(self.home/'actions').read_text())
        for step in range(1,5):
            self.assertEqual(out.count(str(step)+'/4'),1)

    def test_failure(self):
        out=self.run_ui('arch','C',broken=True)
        self.assertIn('download failed',out)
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
