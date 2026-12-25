"""Updates operate on Quickintosh generations and never on the host OS."""
from pathlib import Path
import importlib.util
import io
import json
import os
import shutil
import subprocess
import tempfile
import unittest
import urllib.error
import urllib.request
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
        self.install_hook = u.install_login_hook
        self.enterContext(patch.object(u,'install_login_hook'))

    def test_login_hook_installs_missing_target_without_switching_bundle(self):
        arch = Path(self.candidate['bundle'])/'arch'
        for name in ('install.py', 'launcher.py', 'update.py'):
            shutil.copy2(ROOT/'arch'/name, arch/name)
        record = u.HOME/'.local/state/quickintosh-arch/installation.json'
        u.write(record, u.read(u.RECORD))
        target = u.HOME/'.config/systemd/user/quickintosh-graphical-session.target'
        self.install_hook(self.candidate)
        self.assertIn('BindsTo=graphical-session.target', target.read_text())
        self.assertIn(str(target), u.read(record)['files'])
        self.assertEqual(u.read(record)['bundle'], str(self.bundle))
        target.write_text('custom')
        self.install_hook(self.candidate)
        self.assertEqual(target.read_text(), 'custom')

    def test_install_reuses_fresh_offer(self):
        with patch.object(u, 'remote_revision', return_value='b'*40) as remote, \
             patch.object(u, 'prepare', return_value=self.candidate), patch.object(u, 'apply'):
            u.check(True)
            u.perform('download')
            remote.assert_called_once()

    def test_source_cache_uses_exact_commits_without_worktree_edits(self):
        repo = self.base/'upstream'
        repo.mkdir()
        def git(*args):
            return subprocess.check_output(['git', '-C', str(repo), *args], text=True).strip()
        git('init','--quiet')
        path = repo/'sample'
        def commit(value):
            path.write_text(value)
            git('add','sample')
            git('-c','user.name=Fixture','-c','user.email=test@example.org','commit','-qm',value)
            return git('rev-parse','HEAD')
        before = commit('one')
        after = commit('two')
        path.write_text('unsaved')
        with patch.object(u, 'REPOSITORY', repo.as_uri()), tempfile.TemporaryFile(mode='w+') as stream:
            first=u.source_ref(before, stream)
            second=u.source_ref(after, stream)
            self.assertIn('source.git?', first)
            self.assertTrue(second.endswith(after))
            self.assertEqual(u.source_ref(after, stream),second)
            u.HOME.mkdir(exist_ok=True,parents=True)
            (u.HOME/'quickintosh').symlink_to(repo)
            self.assertIn('/quickintosh?',u.source_ref(before,stream))
            self.assertEqual(path.read_text(),'unsaved')
            self.assertEqual(git('rev-parse','HEAD'),after)
            self.assertEqual(subprocess.check_output(['git','-C',str(u.ROOT/'updates/source.git'),'show',after+':sample'],text=True),'two')

    def test_source_cache_fetch_starts_no_background_maintenance(self):
        # git fetch spawns a detached "git maintenance run --auto" that keeps writing into the
        # cache after source_ref returns, outside the update lock (and races any cleanup).
        repo = self.base/'upstream'
        repo.mkdir()
        def git(*args):
            return subprocess.check_output(['git', '-C', str(repo), *args], text=True).strip()
        git('init','--quiet')
        (repo/'sample').write_text('one')
        git('add','sample')
        git('-c','user.name=Fixture','-c','user.email=test@example.org','commit','-qm','one')
        target = git('rev-parse','HEAD')
        real_run = subprocess.run
        fetches = []
        def run(argv, *args, **kwargs):
            if 'fetch' in argv:
                fetches.append(kwargs.get('env') or {})
            return real_run(argv, *args, **kwargs)
        with patch.object(u, 'REPOSITORY', repo.as_uri()), patch.object(u.subprocess, 'run', run), \
                tempfile.TemporaryFile(mode='w+') as stream:
            u.source_ref(target, stream)
        self.assertTrue(fetches)
        for env in fetches:
            config = {env[f'GIT_CONFIG_KEY_{i}']: env[f'GIT_CONFIG_VALUE_{i}']
                      for i in range(int(env.get('GIT_CONFIG_COUNT', '0')))}
            self.assertEqual(config.get('maintenance.auto'), 'false')
            self.assertEqual(config.get('gc.auto'), '0')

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
        # Not app.slice: systemd-oomd may kill a whole scope there, desktop included.
        run.assert_called_once_with(['systemd-run','--user','--scope','--slice=session.slice','--collect','--quiet',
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

    def test_local_build_survives_scheduled_download_and_allows_manual_update(self):
        candidate = dict(self.candidate, localBuild=True)
        u.write(u.UPDATES/'pending.json', candidate)
        with patch.object(u,'remote_revision') as remote:
            u.perform('auto')
            remote.assert_not_called()
            self.assertEqual(u.status()['pending'], candidate)
            (u.UPDATES/'pending.json').unlink()
            u.write(u.RECORD,dict(u.installed(),localRevision='a'*40))
            self.assertTrue(u.status()['autoDownload'])
            self.assertTrue(u.status()['localBuild'])
            u.perform('auto')
            remote.assert_not_called()
        with patch.object(u,'prepare',return_value=self.candidate) as prepare, patch.object(u,'apply') as apply:
            u.perform('download','b'*40)
            prepare.assert_called_once_with('b'*40)
            apply.assert_called_once_with(self.candidate,next_login=True)
        # An old marker cannot pin a different release.
        u.write(self.bundle/'update.json', {'revision':'c'*40})
        self.assertFalse(u.status()['localBuild'])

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

class ShellState(unittest.TestCase):
    """The live check compares what the user chose, for every kind of wallpaper."""
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        for key, path in {'HOME':'home', 'ROOT':'home/.local/share/quickintosh', 'RECORD':'state/installation.json'}.items():
            self.enterContext(patch.object(u, key, self.base/path))
        source = self.base/'hash-quickintosh-source-test'
        source.mkdir()
        (source/'shell.qml').touch()
        (self.base/'bundle').mkdir()
        (self.base/'bundle/shell').symlink_to(source)
        u.write(u.RECORD, dict(platform='arch', bundle=str(self.base/'bundle')))
        self.replies = {
            'status': 'ready\n',
            'list': json.dumps([{'config_path':str(source/name)} for name in ('shell.qml','settings.qml')]),
            'monitors': json.dumps([dict(name='eDP-1',width=1920,height=1200,scale=1,refreshRate=165.0)]),
            'wallpaperVideo': self.video(),
        }
        self.configure(path='/pictures/a.jpg')
        def run(args, **kwargs):
            reply = next(value for key, value in self.replies.items() if key in [str(arg) for arg in args])
            return subprocess.CompletedProcess(args, 0, stdout=reply)
        self.enterContext(patch.object(u, 'run', side_effect=run))

    def video(self, *streams, busy=False, error=''):
        return json.dumps(dict(measuring=False, busy=busy, error=error, streams=list(streams)))

    def configure(self, **wallpaper):
        u.write(u.HOME/'.config/quickintosh/shell-config.json', dict(wallpaper=wallpaper))

    def test_stalled_shell_restarts_once_before_live_update(self):
        timeout = subprocess.TimeoutExpired(['quickintosh', 'ipc', 'call', 'rice', 'status'], 8)
        with patch.object(u, 'shell_state', side_effect=[timeout, {'ready': True}, timeout, timeout]), \
                patch.object(u, 'restart_shell') as restart:
            self.assertEqual(u.preflight_shell_state(), {'ready': True})
            restart.assert_called_once()
            with self.assertRaises(subprocess.TimeoutExpired):
                u.preflight_shell_state()
            self.assertEqual(restart.call_count, 2)

    def test_monitor_timeout_does_not_restart_shell(self):
        timeout = subprocess.TimeoutExpired(['hyprctl', '-j', 'monitors'], 8)
        with patch.object(u, 'shell_state', side_effect=timeout), patch.object(u, 'restart_shell') as restart:
            with self.assertRaises(subprocess.TimeoutExpired):
                u.preflight_shell_state()
            restart.assert_not_called()

    def test_static_wallpaper_does_not_need_the_video_service(self):
        # The service only loads with a video. The IPC client reports a missing target on stdout and exits 0.
        loaded = u.shell_state()
        self.replies['wallpaperVideo'] = 'Target not found.\n'
        self.assertEqual(u.shell_state(), loaded)

    def test_failed_video_conversion_does_not_block_updates(self):
        self.replies['wallpaperVideo'] = self.video(error='Video preparation stopped')
        u.shell_state()
        self.replies['wallpaperVideo'] = self.video(busy=True)
        with self.assertRaisesRegex(RuntimeError, 'Wait for the wallpaper'):
            u.shell_state()

    def test_video_is_compared_without_measurements(self):
        # Frame sizes exist only while diagnostics are measuring, which a restart stops.
        self.replies['wallpaperVideo'] = self.video(dict(path='/a.mp4', frames=dict(width=3840, height=2160)))
        measured = u.shell_state()
        for stream in (dict(path='/a.mp4', frames=dict(width=-1, height=-1)), dict(path='/a.mp4')):
            self.replies['wallpaperVideo'] = self.video(stream)
            self.assertEqual(u.shell_state(), measured)
        self.replies['wallpaperVideo'] = 'Target not found.'
        self.assertNotEqual(u.shell_state(), measured)

    def test_new_default_options_are_not_a_wallpaper_change(self):
        before = u.shell_state()
        self.configure(path='/pictures/a.jpg', videoPath='', perDisplay={}, addedInThisRelease=True)
        self.assertEqual(u.shell_state(), before)
        for change in (dict(path='/pictures/b.jpg'), dict(path='/pictures/a.jpg', lockscreenPath='/b.jpg'),
                       dict(path='/pictures/a.jpg', perDisplay={'eDP-1':{'path':'/b.jpg'}}), {}):
            with self.subTest(change=change):
                self.configure(**change)
                self.assertNotEqual(u.shell_state(), before)

    def test_slideshow_may_advance_during_the_update(self):
        for rotation in (dict(shuffleEnabled=True), dict(cycling=True), dict(perDisplay={'eDP-1':{'cycling':True}})):
            with self.subTest(rotation=rotation):
                self.configure(path='/a.jpg', lockscreenPath='/lock.jpg', **rotation)
                self.replies['wallpaperVideo'] = 'Target not found.'
                before = u.shell_state()
                self.configure(path='/b.jpg', lockscreenPath='/lock.jpg', **rotation)
                self.replies['wallpaperVideo'] = self.video(dict(path='/b.mp4'))
                self.assertEqual(u.shell_state(), before)
                self.configure(path='/b.jpg', lockscreenPath='/other.jpg', **rotation)
                self.assertNotEqual(u.shell_state(), before)

    def test_display_changes_are_still_detected(self):
        before = u.shell_state()
        self.replies['monitors'] = self.replies['monitors'].replace('165.0', '60.0')
        self.assertNotEqual(u.shell_state(), before)

    def test_unreadable_reply_names_the_command(self):
        for key in ('list', 'monitors', 'wallpaperVideo'):
            with self.subTest(key=key), patch.dict(self.replies, {key:'Unexpected text'}):
                with self.assertRaisesRegex(RuntimeError, key+'.*Unexpected text'):
                    u.shell_state()


class Cache(unittest.TestCase):
    """Pinned Cachix outputs replace local evaluation and compilation."""
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.enterContext(patch('sys.stderr',new_callable=io.StringIO))
        self.enterContext(patch('sys.stdout',new_callable=io.StringIO))
        for key, path in {'HOME':'home', 'ROOT':'home/.local/share/quickintosh', 'STATE':'state', 'UPDATES':'state/updates',
                          'RECORD':'state/installation.json', 'STORE':'store', 'NIX_CONF_DIR':'etc/nix'}.items():
            self.enterContext(patch.object(u, key, self.base/path))
        u.STORE.mkdir()
        self.target = 'c'*40
        self.outputs = {'bundle':'/nix/store/'+'a'*32+'-quickintosh-arch-bundle', 'arch-mesa':'/nix/store/'+'b'*32+'-nixGLIntel'}
        self.record(platform='arch')
        self.enterContext(patch.object(u,'metadata',return_value={'revision':self.target}))
        self.enterContext(patch.object(u,'module'))
        self.enterContext(patch.object(u,'source_ref',return_value='github:Quickintosh/quickintosh/'+self.target))
        self.calls = []

    def record(self, **values):
        u.write(u.RECORD, dict(dict(platform='arch',bundle=str(self.base/'bundle'),graphics=True), **values))

    def run_nix(self, fail_fast=False):
        def run(args, **kwargs):
            args = [str(arg) for arg in args]
            self.calls.append(args)
            link = Path(args[args.index('--out-link')+1])
            if '--max-jobs' in args and args[args.index('--max-jobs')+1] == '0':
                if fail_fast:
                    link.symlink_to(u.STORE/'partial')
                    raise subprocess.CalledProcessError(1, args)
                (u.STORE/Path(args[-1]).name).mkdir(exist_ok=True)
                link.symlink_to(u.STORE/Path(args[-1]).name)
                return subprocess.CompletedProcess(args, 0)
            (u.STORE/'farm').mkdir(exist_ok=True)
            for key in ('bundle','graphics','ardia','discord'):
                (u.STORE/key).mkdir(exist_ok=True)
                member = u.STORE/'farm'/key
                if not member.exists():
                    member.symlink_to(u.STORE/key)
            link.symlink_to(u.STORE/'farm')
            return subprocess.CompletedProcess(args, 0, stdout='[{}]')
        return patch.object(u,'run',side_effect=run)

    def response(self, body):
        stream = MagicMock()
        stream.__enter__.return_value = io.BytesIO(body if isinstance(body, bytes) else json.dumps(body).encode())
        return stream

    def test_pinned_outputs_are_validated(self):
        with patch.object(urllib.request,'urlopen',return_value=self.response(self.outputs)) as urlopen:
            self.assertEqual(u.pinned_outputs(self.target), self.outputs)
        request = urlopen.call_args.args[0]
        self.assertIn('/releases/download/arch-'+self.target+'/outputs.json', request.full_url)
        self.assertIn('timeout', urlopen.call_args.kwargs)
        wrong = dict(self.outputs, bundle='/nix/store/short-quickintosh-arch-bundle')
        injected = dict(self.outputs, **{'arch-mesa':self.outputs['arch-mesa']+"'; rm -rf ~"})
        for body in (b'not json', b'[]', json.dumps(wrong).encode(), json.dumps(injected).encode(),
                     json.dumps({'bundle':self.outputs['bundle']}).encode(), b' '*(1<<17)):
            with self.subTest(body=body[:40]), patch.object(urllib.request,'urlopen',return_value=self.response(body)):
                self.assertIsNone(u.pinned_outputs(self.target))
        for error in (urllib.error.URLError('offline'), urllib.error.HTTPError('x',404,'missing',{},None), TimeoutError()):
            with self.subTest(error=error), patch.object(urllib.request,'urlopen',side_effect=error):
                self.assertIsNone(u.pinned_outputs(self.target))

    def test_prepare_substitutes_pinned_paths_without_evaluation(self):
        with patch.object(u,'pinned_outputs',return_value=self.outputs), self.run_nix():
            candidate = u.prepare(self.target)
        self.assertTrue(self.calls)
        self.assertFalse(any('getFlake' in ' '.join(c) for c in self.calls))
        stage = u.ROOT/'updates'/self.target
        self.assertIn(['--max-jobs','0','--out-link',str(stage/'closure/bundle'),self.outputs['bundle']], [c[4:9] for c in self.calls])
        self.assertIn(self.outputs['arch-mesa'], [c[-1] for c in self.calls])
        self.assertEqual(candidate['bundle'], str(stage/'closure/bundle'))
        self.assertEqual(candidate['graphics'], str(stage/'closure/graphics'))
        self.assertEqual(u.read(stage/'candidate.json'), candidate)

    def test_failed_substitution_falls_back_to_evaluation(self):
        with patch.object(u,'pinned_outputs',return_value=self.outputs), self.run_nix(fail_fast=True):
            candidate = u.prepare(self.target)
        self.assertIn('--max-jobs', self.calls[0])
        self.assertEqual(self.calls[0][self.calls[0].index('--max-jobs')+1], '0')
        self.assertIn('getFlake', ' '.join(self.calls[1]))
        self.assertEqual(len(self.calls), 2)
        self.assertEqual(candidate['bundle'], str(u.ROOT/'updates'/self.target/'closure/bundle'))
        self.assertIn('Quickintosh '+self.target, (u.UPDATES/'build.log').read_text())

    def test_evaluation_without_pinned_outputs_uses_a_parallel_budget(self):
        with patch.object(u,'pinned_outputs',return_value=None), self.run_nix():
            u.prepare(self.target)
        self.assertEqual(len(self.calls), 1)
        command = self.calls[0]
        self.assertIn('getFlake', ' '.join(command))
        jobs, cores = command[command.index('--max-jobs')+1], command[command.index('--cores')+1]
        self.assertEqual(jobs, cores)
        self.assertNotEqual(jobs, '0')

    def test_pinned_optional_app_and_candidate_reuse(self):
        self.record(ardia=True)
        app = u.STORE/'quickintosh-ardia-0.2.51'
        app.mkdir()
        with patch.object(u,'pinned_outputs',return_value=dict(self.outputs,ardia=str(app))) as lookup, self.run_nix():
            candidate=u.prepare(self.target)
            self.assertEqual(Path(candidate['ardia']).resolve(),app)
            self.assertEqual(u.prepare(self.target),candidate)
            lookup.assert_called_once()
            self.assertFalse(any('--expr' in cmd for cmd in self.calls))
            Path(candidate['graphics']).unlink()
            u.prepare(self.target)
            self.assertEqual(lookup.call_count,2)

    def test_retire_only_unprotected_roots(self):
        root = u.ROOT/'updates'
        for letter in 'abcde0':
            folder = root/(letter*40)/'closure'
            folder.mkdir(parents=True)
            (folder/'bundle').symlink_to(u.STORE/'pkg')
        (root/('d'*40)/'closure'/'notes').write_text('keep')
        (root/('f'*40)).symlink_to(root/('a'*40))
        u.retire_updates(dict(revision='a'*40), dict(revision='b'*40,desktopRevision='0'*40),
                         dict(revision='c'*40, graphics=str(root/('e'*40)/'closure/graphics')))
        for letter in 'abcef0':
            self.assertTrue((root/(letter*40)/'closure/bundle').is_symlink())
        self.assertFalse((root/('d'*40)/'closure/bundle').is_symlink())
        self.assertEqual((root/('d'*40)/'closure/notes').read_text(),'keep')

    def test_repair_failure_preserves_original_links(self):
        with patch.object(u,'pinned_outputs',return_value=self.outputs), self.run_nix():
            first=u.prepare(self.target)
            Path(first['graphics']).unlink()
            with patch.object(u,'module',side_effect=RuntimeError('invalid')):
                with self.assertRaisesRegex(RuntimeError,'invalid'):
                    u.prepare(self.target)
        self.assertTrue(Path(first['bundle']).is_dir())
        stage = Path(first['bundle']).parent.parent
        self.assertEqual(u.read(stage/'candidate.json'),first)
        self.assertFalse(list(stage.glob('closure-*')))

    def test_incomplete_pending_is_not_offered_at_login(self):
        with patch.object(u,'pinned_outputs',return_value=self.outputs), self.run_nix():
            candidate=u.prepare(self.target)
        u.write(u.UPDATES/'pending.json',candidate)
        Path(candidate['graphics']).unlink()
        self.assertFalse(u.status()['canApplyPrepared'])
        self.assertFalse(u.status()['pending'])
        with patch.object(u,'activate') as activate:
            u.perform('login')
            activate.assert_not_called()

    def test_low_space_before_download(self):
        with patch.object(u.shutil,'disk_usage') as disk, patch.object(u,'pinned_outputs') as remote:
            disk.return_value.free=1
            with self.assertRaisesRegex(RuntimeError,'Low disk space'):
                u.prepare(self.target)
            remote.assert_not_called()

    def test_optional_paths_are_whitelisted(self):
        outputs=dict(self.outputs,ardia='/nix/store/'+'a'*32+'-quickintosh-ardia-0.2.51',discord='/tmp/discord')
        with patch.object(urllib.request,'urlopen',return_value=self.response(outputs)):
            self.assertEqual(u.pinned_outputs(self.target),dict(self.outputs,ardia=outputs['ardia']))

    def test_selected_apps_evaluate_the_flake(self):
        for values in (dict(ardia=True), dict(discord=True)):
            with self.subTest(values=values):
                self.calls.clear()
                shutil.rmtree(u.ROOT/'updates', ignore_errors=True)
                self.record(**values)
                with patch.object(u,'pinned_outputs',return_value=self.outputs), self.run_nix():
                    u.prepare(self.target)
                self.assertTrue(all('getFlake' in ' '.join(c) for c in self.calls))
                self.assertFalse(any(c[c.index('--max-jobs')+1] == '0' for c in self.calls))

    def test_revision_mismatch_is_rejected(self):
        for pinned in (self.outputs, None):
            with self.subTest(pinned=bool(pinned)), patch.object(u,'pinned_outputs',return_value=pinned), self.run_nix(), \
                    patch.object(u,'metadata',return_value={'revision':'d'*40}):
                shutil.rmtree(u.ROOT/'updates', ignore_errors=True)
                with self.assertRaisesRegex(RuntimeError,'does not match'):
                    u.prepare(self.target)

    def test_store_paths_must_be_immutable(self):
        def run(args, **kwargs):
            args = [str(arg) for arg in args]
            (self.base/'mutable').mkdir(exist_ok=True)
            Path(args[args.index('--out-link')+1]).symlink_to(self.base/'mutable')
            return subprocess.CompletedProcess(args, 0, stdout='[{}]')
        with patch.object(u,'pinned_outputs',return_value=self.outputs), patch.object(u,'run',side_effect=run):
            with self.assertRaisesRegex(RuntimeError,'Incomplete'):
                u.prepare(self.target)

    def test_arch_trusts_the_cache_once(self):
        expected = 'extra-substituters = '+u.CACHE_URL+'\nextra-trusted-public-keys = '+u.CACHE_KEY+'\n'
        with patch.object(u,'run') as run:
            u.ensure_binary_cache()
        command = run.call_args.args[0]
        self.assertEqual(command[:4], ['sudo','--','sh','-c'])
        script = ' '.join(str(part) for part in command)
        for text in ('extra-substituters = '+u.CACHE_URL, 'extra-trusted-public-keys = '+u.CACHE_KEY,
                     '!include quickintosh.conf', 'nix.conf', 'try-restart nix-daemon.service', str(u.NIX_CONF_DIR)):
            self.assertIn(text, script)
        self.assertIn(expected, command)
        u.NIX_CONF_DIR.mkdir(parents=True)
        (u.NIX_CONF_DIR/'quickintosh.conf').write_text(expected)
        with patch.object(u,'run') as run:
            u.ensure_binary_cache()
            run.assert_not_called()
        (u.NIX_CONF_DIR/'quickintosh.conf').write_text(expected.replace(u.CACHE_KEY, 'other'))
        with patch.object(u,'run') as run:
            u.ensure_binary_cache()
            run.assert_called_once()

    def test_nixos_configures_the_cache_declaratively(self):
        self.record(platform='nixos')
        with patch.object(u,'run') as run:
            u.ensure_binary_cache()
            run.assert_not_called()

    def test_only_the_interactive_installer_asks_for_sudo(self):
        for command, tty, expected in (('install', True, 1), ('install', False, 0), ('download', True, 0)):
            with self.subTest(command=command, tty=tty), patch('sys.stdin') as stdin, \
                    patch.object(u,'ensure_binary_cache') as ensure, patch.object(u,'prepare',return_value={}) as prepare, \
                    patch.object(u,'apply'), patch.object(u,'status',return_value={'installed':'a'*40,'autoDownload':True}):
                stdin.isatty.return_value = tty
                u.perform(command, self.target)
                self.assertEqual(ensure.call_count, expected)
                prepare.assert_called_once_with(self.target)

    def test_failed_sudo_only_warns(self):
        with patch('sys.stdin') as stdin, patch.object(u,'run',side_effect=subprocess.CalledProcessError(1,'sudo')), \
                patch.object(u,'prepare',return_value={}) as prepare, patch.object(u,'apply'), \
                patch.object(u,'status',return_value={'installed':'a'*40,'autoDownload':True}):
            stdin.isatty.return_value = True
            u.perform('install', self.target)
            prepare.assert_called_once_with(self.target)
        self.assertIn('slower', __import__('sys').stderr.getvalue())


if __name__=='__main__': unittest.main()
