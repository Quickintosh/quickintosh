import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'modules/quickintosh/settings'))
import system_updates as updates


class Updates(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.lock = self.root/'flake.lock'
        (self.root/'flake.nix').touch()
        self.nodes = {'root':{'inputs':{'src':'src','local':'local','git':'git','follows':['src']}},
                      'local':{'original':{'type':'path','path':'/absent'}},
                      'git':{'original':{'type':'git','url':'file:///other'}},
                      'src':{'original':{'type':'github'},'locked':{'rev':'old'}}}
        self.original = json.dumps({'nodes':self.nodes})
        self.lock.write_text(self.original)
        self.enterContext(patch.object(updates,'CONFIG',self.root))
        self.enterContext(patch.dict(os.environ,QUICKINTOSH_PLATFORM='nixos'))

    def test_preview_does_not_write_the_live_lock(self):
        def check(command):
            self.assertEqual(command[3:6],['flake','update','src'])
            self.assertNotIn('--json',command)
            self.assertNotIn('--all',command)
            output=Path(command[command.index('--output-lock-file')+1])
            self.assertNotEqual(output.parent,self.root)
            self.nodes['src']['locked']['rev']='new'
            output.write_text(json.dumps({'nodes':self.nodes}))
        with patch.object(updates,'invoke',side_effect=check):
            self.assertEqual(updates.check()['changes'],[dict(input='src',before='old',after='new')])
        self.assertEqual(self.lock.read_text(),self.original)

    def test_local_only_never_means_update_all(self):
        del self.nodes['root']['inputs']['src']
        self.lock.write_text(json.dumps({'nodes':self.nodes}))
        with patch.object(updates,'invoke') as invoke:
            self.assertEqual(updates.check()['changes'],[])
            invoke.assert_not_called()
            with self.assertRaises(RuntimeError):
                updates.install()

    def test_helper_applies_only_remote_inputs(self):
        with patch.object(updates,'provider',return_value='nix-helper'),patch.object(subprocess,'call') as call:
            updates.install()
            self.assertEqual(call.call_args.args[0],[updates.HELPER,'upgrade','src'])
            self.assertEqual(call.call_args.kwargs['env']['NIX_HELPER_CONFIG_ROOT'],str(self.root))

    def test_failed_native_boot_restores_lock(self):
        def execute(command,**kwargs):
            if command[0]==updates.BIN/'nix':
                self.lock.write_text('new')
                return
            self.assertIn('boot',command)
            raise subprocess.CalledProcessError(1,command)
        with patch.object(updates,'provider',return_value='flake'),patch.object(subprocess,'run',side_effect=execute):
            with self.assertRaises(subprocess.CalledProcessError):
                updates.install()
        self.assertEqual(self.lock.read_text(),self.original)

    def test_arch_preview_and_install(self):
        with patch.dict(os.environ,QUICKINTOSH_PLATFORM='arch'),patch.object(
                updates,'invoke',return_value='kitty 1.2 -> 1.3\n'),patch.object(subprocess,'call') as call:
            self.assertEqual(updates.check()['changes'],[dict(input='kitty',before='1.2',after='1.3')])
            updates.install()
            call.assert_called_once_with(['/usr/bin/sudo','--','/usr/bin/pacman','-Syu'])
