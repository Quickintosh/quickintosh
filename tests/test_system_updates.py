"""Updates operate on Quickintosh generations and never on the host OS."""
from pathlib import Path
import importlib.util
import io
import json
import os
import subprocess
import tempfile
import unittest
from unittest.mock import patch, MagicMock

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('quickintosh_update_test', ROOT/'arch/update.py')
u = importlib.util.module_from_spec(spec)
spec.loader.exec_module(u)


class Updates(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        (self.base/'runtime').mkdir()
        self.enterContext(patch.dict(os.environ,XDG_RUNTIME_DIR=str(self.base/'runtime')))
        self.enterContext(patch('sys.stderr',new_callable=io.StringIO))
        for key, path in {'HOME':'home', 'ROOT':'home/.local/share/quickintosh',
                          'STATE':'state', 'UPDATES':'state/updates', 'RECORD':'state/installation.json'}.items():
            self.enterContext(patch.object(u, key, self.base/path))
        self.bundle = self.base/'bundle'
        self.bundle.mkdir()
        (self.bundle/'arch').mkdir()
        (self.bundle/'arch/session.nix').write_text('module')
        u.write(self.bundle/'update.json', {'revision':'a'*40})
        u.write(u.RECORD, dict(platform='nixos',bundle=str(self.bundle),files={}))
        self.candidate = dict(revision='b'*40, bundle=str(self.base/'next'))
        Path(self.candidate['bundle']).mkdir()
        (Path(self.candidate['bundle'])/'arch').mkdir()
        (Path(self.candidate['bundle'])/'arch/session.nix').write_text('module')
        self.enterContext(patch('sys.stdout',new_callable=io.StringIO))
        self.enterContext(patch.object(u,'install_login_hook'))

    def test_check_only_compares_quickintosh_revision(self):
        with patch.object(u, 'remote_revision', return_value='b'*40):
            result = u.check(True)
        self.assertEqual(result['available'], 'b'*40)
        self.assertEqual(result['installed'], 'a'*40)
        self.assertNotIn('changes', result)
        self.assertEqual(u.read(u.RECORD)['bundle'], str(self.bundle))

    def test_unchanged_revision_and_local_build(self):
        with patch.object(u,'remote_revision',return_value='a'*40):
            self.assertEqual(u.check(True)['available'], '')
        (self.bundle/'update.json').unlink()
        with patch.object(u,'remote_revision',return_value='a'*40):
            self.assertEqual(u.check(True)['available'], 'a'*40)

    def test_download_never_restarts_and_survives_login(self):
        with patch.object(u,'session_running',return_value=True), patch.object(u,'activate') as activate:
            u.apply(self.candidate, next_login=True)
            activate.assert_not_called()
        self.assertEqual(u.status()['pending']['revision'],'b'*40)
        pending = u.status()['pending']
        with patch.object(u,'session_running',return_value=False), patch.object(u,'activate') as activate:
            u.perform('login')
            activate.assert_called_once_with(pending)

    def test_plugins_compositor_and_config_schedule_login(self):
        for part in ['runtime/bin/Hyprland','geometry','glass','runtime/bin/start-hyprland']:
            old = self.bundle/part
            new = Path(self.candidate['bundle'])/part
            old.parent.mkdir(parents=True,exist_ok=True)
            new.parent.mkdir(parents=True,exist_ok=True)
            old.write_text('old')
            new.write_text('new')
        for base in [self.bundle,Path(self.candidate['bundle'])]:
            (base/'hypr').mkdir()
            (base/'hypr/config.lua').write_text('same')
        reasons = u.restart_reasons(self.candidate,u.installed())
        self.assertIn('Compositor',reasons)
        self.assertIn('Compositor plugins',reasons)
        self.assertIn('Glass plugin',reasons)
        self.assertNotIn('Desktop configuration',reasons)
        with patch.object(u,'session_running',return_value=True), patch.object(u,'activate') as activate:
            u.apply(self.candidate)
            activate.assert_not_called()
        self.assertIn('Compositor',u.status()['pending']['reasons'])

    def test_restart_escapes_transient_update_service(self):
        with patch.object(u,'run') as run:
            u.restart_shell()
        run.assert_called_once_with(['systemd-run','--user','--scope','--collect','--quiet',
                                     u.ROOT/'bin/rice-shell','restart'],timeout=100)

    def test_compatible_update_restarts_only_shell(self):
        # Equal files copied to different bundles must remain compatible.
        for base in [self.bundle,Path(self.candidate['bundle'])]:
            (base/'hypr').mkdir()
            (base/'hypr/config.lua').write_text('same')
        self.assertEqual(u.restart_reasons(self.candidate,u.installed()),[])
        with patch.object(u,'session_running',return_value=True),patch.object(u,'activate') as activate,patch.dict(os.environ,QUICKINTOSH_SESSION='1',HYPRLAND_INSTANCE_SIGNATURE='fixture',WAYLAND_DISPLAY='fixture'):
            u.apply(self.candidate)
            activate.assert_called_once_with(self.candidate,live=True)

    def test_config_only_update_applies_without_login(self):
        for bundle,text in [(self.bundle,'old'),(Path(self.candidate['bundle']),'new')]:
            (bundle/'hypr').mkdir();(bundle/'hypr/hyprland.lua').write_text(text)
        with patch.object(u,'session_running',return_value=True),patch.object(u,'activate') as activate,patch.dict(os.environ,HYPRLAND_INSTANCE_SIGNATURE='fixture',WAYLAND_DISPLAY='fixture'):
            u.apply(self.candidate)
            activate.assert_called_once_with(self.candidate,live=True,reload_config=True)
        self.assertFalse((u.UPDATES/'pending.json').exists())

    def test_prepared_install_does_not_repeat_network_or_build(self):
        u.write(u.UPDATES/'pending.json',self.candidate)
        with patch.object(u,'apply') as apply,patch.object(u,'check') as check,patch.object(u,'prepare') as prepare:
            u.perform('install')
            apply.assert_called_once_with(self.candidate)
            check.assert_not_called();prepare.assert_not_called()

    def test_partial_apply_keeps_original_candidate_and_is_not_repeated(self):
        plan=dict(reasons=['Glass plugin'],reloadConfig=False,partial=True)
        hybrid=dict(self.candidate,bundle='/nix/store/fixture-hybrid')
        with patch.object(u,'session_running',return_value=True),patch.object(u,'application_plan',return_value=plan),patch.object(u,'partial_candidate',return_value=hybrid) as prepare,patch.object(u,'activate') as activate,patch.dict(os.environ,HYPRLAND_INSTANCE_SIGNATURE='fixture',WAYLAND_DISPLAY='fixture'):
            u.apply(self.candidate)
            activate.assert_called_once_with(hybrid,live=True)
            pending=u.read(u.UPDATES/'pending.json')
            self.assertEqual(pending['bundle'],self.candidate['bundle']);self.assertTrue(pending['partiallyApplied'])
            u.apply(self.candidate)
            self.assertEqual(activate.call_count,1);self.assertEqual(prepare.call_count,1)

    def test_frame_capture_command_update_is_reloadable(self):
        for bundle,text in [(self.bundle,'old'),(Path(self.candidate['bundle']),'new')]:
            (bundle/'window-frames/lib').mkdir(parents=True)
            (bundle/'window-frames/lib/quickintosh-window-frames.so').write_text(text)
        plan=u.application_plan(self.candidate,u.installed())
        self.assertEqual(plan['reasons'],[])
        self.assertTrue(plan['reloadConfig'])

    def test_native_minimize_replaces_exact_loaded_generation(self):
        name = 'quickintosh-minimize'
        def library(root, text):
            path = root/'window-frames/lib'/(name+'.so')
            path.parent.mkdir(parents=True)
            path.write_text(text)
            return path
        previous = library(self.base/'earlier', 'old')
        library(self.bundle, 'old')
        new = library(Path(self.candidate['bundle']), 'new')
        plan = u.application_plan(self.candidate, u.installed())
        self.assertEqual(plan, dict(reasons=[], reloadConfig=True, partial=False))
        actions = []
        def run(args, **kwargs):
            if args[1] == 'plugins':
                return MagicMock(stdout=json.dumps([{'name':name}]))
            actions.append(args[1:])
            return MagicMock(stdout='ok')
        with patch.object(u, 'mapped_window_plugins', return_value={previous}), patch.object(u, 'run', side_effect=run):
            u.sync_window_plugins(self.bundle, self.candidate['bundle'])
            self.assertEqual(actions, [['plugin','unload',previous], ['plugin','load',new]])
            actions.clear()
            previous.write_text('unrecognized')
            with self.assertRaisesRegex(RuntimeError, 'Unexpected loaded version'):
                u.sync_window_plugins(self.bundle, self.candidate['bundle'])
            self.assertEqual(actions, [])

    def test_partial_generation_preserves_running_native_files(self):
        new=Path(self.candidate['bundle'])
        for bundle,text in [(self.bundle,'old'),(new,'new')]:
            for part in ['shell','hypr','glass','geometry','window-frames']:
                (bundle/part).mkdir();(bundle/part/'value').write_text(text)
        captured={}
        def run(args,**kwargs):
            if 'add-path' in args:
                staged=Path(args[-1])
                captured.update({name:(staged/name/'value').read_text() for name in ['shell','hypr','glass','geometry','window-frames']})
                return subprocess.CompletedProcess(args,0,stdout='/nix/store/fixture-hybrid\n')
            return subprocess.CompletedProcess(args,0)
        with patch.object(u,'run',side_effect=run):hybrid=u.partial_candidate(self.candidate,u.installed())
        self.assertEqual(captured,dict(shell='new',hypr='old',glass='old',geometry='old',**{'window-frames':'old'}))
        self.assertEqual(hybrid['bundle'],'/nix/store/fixture-hybrid')
        self.assertEqual(self.candidate['bundle'],str(new))

    def test_double_update_is_rejected(self):
        with u.guard():
            with self.assertRaisesRegex(RuntimeError,'Another Quickintosh'):
                u.perform('download')

    def test_failed_download_keeps_installation_and_pending(self):
        original = u.RECORD.read_bytes()
        u.write(u.UPDATES/'pending.json',self.candidate)
        with patch.object(u,'prepare',side_effect=RuntimeError('offline')):
            with self.assertRaisesRegex(RuntimeError,'offline'):
                u.perform('download','b'*40)
        self.assertEqual(u.RECORD.read_bytes(),original)
        self.assertEqual(u.status()['error'],'offline')
        self.assertEqual(u.status()['pending'],self.candidate)

    def test_automatic_download_is_on_by_default_and_respects_opt_out(self):
        self.assertTrue(u.status()['autoDownload'])
        u.write(u.UPDATES/'preferences.json',dict(autoDownload=False))
        self.assertFalse(u.status()['autoDownload'])
        with patch.object(u,'remote_revision') as remote:
            u.perform('auto')
            remote.assert_not_called()

    def test_background_job_is_detached_and_whitelisted(self):
        with patch.object(u,'run') as run:
            u.launch('download')
        command=run.call_args.args[0]
        self.assertIn('--user',command)
        self.assertIn('--collect',command)
        self.assertEqual(command[-1],'download')
        with self.assertRaises(ValueError):u.launch('reboot')

    def test_new_system_module_waits_for_preparation_and_boot(self):
        (Path(self.candidate['bundle'])/'arch/session.nix').write_text('new-module')
        with patch.object(u.subprocess,'run',return_value=subprocess.CompletedProcess([],1)),patch.object(u,'activate') as activate:
            u.apply(self.candidate)
            self.assertTrue(u.status()['pending']['systemSetup'])
            u.perform('login')
            activate.assert_not_called()
        with patch.object(u.subprocess,'run',return_value=subprocess.CompletedProcess([],0)),patch.object(u,'activate') as activate,patch.object(u,'session_running',return_value=False):
            u.perform('login')
            activate.assert_called_once()

    def test_owned_module_migrates_without_touching_host_edits(self):
        spec = importlib.util.spec_from_file_location('register_test', ROOT/'arch/register.py')
        registration=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(registration)
        old='old module'
        text=registration.insert_module('imports = [];\n# custom setting',old)
        migrated=registration.insert_module(text,'new module',previous=old)
        self.assertIn('new module',migrated)
        self.assertIn('# custom setting',migrated)
        with self.assertRaises(ValueError):
            registration.insert_module(text.replace('old module','user edit'),'new module',previous=old)

    def test_login_lock_is_inherited_only_by_the_supervisor(self):
        import fcntl
        runtime=self.base/'runtime'
        with (runtime/'quickintosh-session.lock').open('a') as lock, patch.dict(os.environ,XDG_RUNTIME_DIR=str(runtime),QUICKINTOSH_LOGIN_LOCK_FD=str(lock.fileno())):
            fcntl.flock(lock,fcntl.LOCK_EX)
            self.assertTrue(u.session_running())
            self.assertTrue(u.login_lock_held())
        self.assertFalse(u.login_lock_held())

    def test_failed_activation_restores_real_files_and_manifest(self):
        # Use the real Activation rollback, with only desktop probes stubbed.
        from test_arch_installer import Install, mod
        fixture=Install('test_private_hyprctl_preserves_arguments_without_python')
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        for key,path in {'HOME':fixture.home,'ROOT':fixture.home/'.local/share/quickintosh',
                         'STATE':fixture.home/'.local/state/quickintosh-arch',
                         'UPDATES':fixture.home/'.local/state/quickintosh-arch/updates',
                         'RECORD':fixture.home/'.local/state/quickintosh-arch/installation.json'}.items():
            self.enterContext(patch.object(u,key,path))
        mod.Activation(fixture.home,'nixos').activate(fixture.bundle)
        original=u.RECORD.read_bytes()
        managed=u.ROOT/'scripts/test.sh'
        previous=managed.read_bytes()
        (fixture.bundle/'scripts/test.sh').write_text('#!/bin/sh\nupdated\n')
        candidate=dict(bundle=str(fixture.bundle),revision='b'*40)
        from pathlib import PosixPath
        resolve=PosixPath.resolve
        def immutable(path,*args,**kwargs):
            if path==fixture.bundle:return Path('/nix/store/fixture-bundle')
            return resolve(path,*args,**kwargs)
        with patch.object(PosixPath,'resolve',immutable),patch.object(u,'module',return_value=mod),patch.object(u,'metadata',return_value={}),patch.object(u,'shell_state',side_effect=[{'ok':True},RuntimeError('failed')]),patch.object(u,'restart_shell') as restart,patch.object(u.time,'monotonic',side_effect=[0,100]):
            # Activation still needs the fixture's contents at the resolved path.
            with patch.object(mod.Activation,'_activate',autospec=True) as inner:
                def update(a,bundle,graphics):
                    a.put(managed,'changed',True)
                    a.data['bundle']='new'
                    a.save()
                inner.side_effect=update
                with self.assertRaisesRegex(RuntimeError,'failed'):
                    u.activate(candidate,live=True)
        self.assertEqual(managed.read_bytes(),previous)
        self.assertEqual(json.loads(u.RECORD.read_text()),json.loads(original))
        self.assertEqual(restart.call_count,2)


if __name__=='__main__': unittest.main()
