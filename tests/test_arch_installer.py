"""Activation tests use a throwaway home and bundle, never the current session."""
import subprocess,fcntl,importlib.util,json,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('arch_install',ROOT/'arch/install.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
spec=importlib.util.spec_from_file_location('arch_launcher',ROOT/'arch/launcher.py');launcher=importlib.util.module_from_spec(spec);spec.loader.exec_module(launcher)
class Install(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
  self.base=Path(self.temp.name);self.home=self.base/'home';self.home.mkdir();self.bundle=self.base/'bundle'
  for name in ['runtime/bin','runtime/share/applications','hypr','scripts','config']:(self.bundle/name).mkdir(parents=True)
  for name in ['quickintosh','Hyprland']:(self.bundle/'runtime/bin'/name).write_text('#!/bin/sh\n')
  (self.bundle/'hypr/hyprland.lua').write_text('local rice="/run/current-system/sw/bin/rice-shell"\nlocal f=dofile(os.getenv("HOME") .. "/.config/hypr/remember-floating.lua")\nlocal s="/home/demo/scripts/test.sh"\nlocal state="/home/demo/.local/state/nixos-rice/active-shell"\n')
  (self.bundle/'scripts/test.sh').write_text('#!/bin/sh\necho /home/demo\n/home/demo/scripts/other.sh\n/run/current-system/sw/bin/hyprctl version\n')
  (self.bundle/'config/shells.json').write_text('{"default":"noctalia","shells":{}}')
  (self.bundle/'config/rices.json').write_text('{}')
 def test_audio_bridge_preserves_ladspa_and_uninstalls(self):
  bridge=self.bundle/'shell/settingsapp/windows/ladspa'
  bridge.mkdir(parents=True)
  (bridge/'quickintosh-vst.so').touch()
  a=mod.Activation(self.home,'arch')
  path=self.home/'.config/systemd/user/pipewire.service.d/60-quickintosh-audio.conf'
  with patch.dict(os.environ,{'LADSPA_PATH':'/opt/audio:/usr/lib/ladspa'}):
   a.activate(self.bundle)
  self.assertIn(str(bridge)+':/opt/audio:/usr/lib/ladspa',path.read_text())
  a.uninstall()
  self.assertFalse(path.exists())
 def test_private_hyprctl_preserves_arguments_without_python(self):
  cli=self.bundle/'runtime/bin/hyprctl'
  cli.write_text('#!/bin/sh\nprintf "%s\\n" "$@"\n')
  cli.chmod(0o755)
  for platform in ('nixos','arch'):
   a=mod.Activation(self.home/platform,platform)
   a.activate(self.bundle)
   result=subprocess.check_output([a.root/'bin/hyprctl','-j','clients','two words'],text=True)
   self.assertEqual(result.splitlines(),['-j','clients','two words'])
 def test_toggle_delegates_only_before_dispatch(self):
  close=self.bundle/'runtime/bin/quickintosh-close'
  close.write_text('#!/bin/sh\nexit "$CLOSE_STATUS"\n')
  close.chmod(0o755)
  python=self.bundle/'runtime/bin/python3'
  python.write_text('#!/bin/sh\necho "$2 $3"\n')
  python.chmod(0o755)
  for platform in ('arch','nixos'):
   a=mod.Activation(self.home/platform,platform)
   a.activate(self.bundle)
   for command,code,result,out in [('toggle',0,0,''),('toggle',1,0,'rice-shell toggle'),('toggle',2,2,''),('start',0,0,'rice-shell start')]:
    r=subprocess.run([a.root/'bin/rice-shell',command],env=dict(os.environ,CLOSE_STATUS=str(code)),capture_output=True,text=True)
    self.assertEqual((r.returncode,r.stdout.strip()),(result,out))
 def test_prune_managed_links_only_after_commit(self):
  a=mod.Activation(self.home)
  old=a.root/'builds/quickintosh.12345678'
  old.mkdir(parents=True)
  (old/'bundle').symlink_to('/nix/store/test-old')
  (old/'notes').touch()
  (old/'graphics').symlink_to(self.base)
  a.activate(self.bundle)
  original=Path(a.data['bundle'])
  b=mod.Activation(self.home)
  source=b.root/'builds/quickintosh.ABCDEFGH/bundle'
  source.parent.mkdir()
  source.symlink_to('/nix/store/test-new')
  with self.assertRaises(ValueError):
   b.activate(self.bundle,source=source,finalize=lambda: (_ for _ in ()).throw(ValueError()))
  self.assertTrue(original.exists())
  self.assertTrue((old/'bundle').is_symlink())
  self.assertFalse((a.root/'generations'/b.stamp).exists())
  b.activate(self.bundle, source=source)
  self.assertFalse(original.is_symlink())
  self.assertFalse((old/'bundle').is_symlink())
  self.assertTrue((old/'notes').exists())
  self.assertTrue((old/'graphics').is_symlink())
  self.assertTrue(source.is_symlink())

 def test_missing_user_manager_recovered_before_desktop(self):
  env={'XDG_RUNTIME_DIR':str(self.base),'DBUS_SESSION_BUS_ADDRESS':'unix:path=/dead'}
  def status(n):return subprocess.CompletedProcess([],n)
  with patch.object(subprocess,'run',side_effect=[status(1),status(3),status(0),status(0)]) as run:
   launcher.ensure_user_bus('/usr/bin/',env)
   self.assertEqual(env['DBUS_SESSION_BUS_ADDRESS'],'unix:path='+str(self.base/'bus'))
   self.assertEqual(run.call_args_list[2].args[0],['/usr/bin/systemctl','start',f'user@{os.getuid()}.service'])
  with patch.object(subprocess,'run',return_value=status(0)) as run:
   launcher.ensure_user_bus('/usr/bin/',env)
   self.assertEqual(run.call_count,1)
  with patch.object(subprocess,'run',side_effect=[status(1),status(0),status(1)]):
   with self.assertRaisesRegex(RuntimeError,'D-Bus'):launcher.ensure_user_bus('/usr/bin/',env)
 def test_restore_uses_saved_profile_only(self):
  env={'XDG_CONFIG_HOME':str(self.home)}
  with patch.object(subprocess,'run',return_value=subprocess.CompletedProcess([],0,'{"ready":true}\n{"ok":true}\n')) as run:
   launcher.restore_displays(self.bundle,env)
   run.assert_not_called()
   config=self.home/'quickintosh/displays';config.mkdir(parents=True)
   (config/'saved.json').write_text('{}')
   launcher.restore_displays(self.bundle,env)
   self.assertEqual(json.loads(run.call_args.kwargs['input']),{'action':'restore'})
 def test_portal_recovers_without_duplicate_systemd_bus_owner(self):
  a=mod.Activation(self.home,'nixos')
  a.activate(self.bundle)
  unit=(self.home/'.config/systemd/user/quickintosh-portal-hyprland.service').read_text()
  self.assertNotIn('BusName=',unit)
  self.assertIn('Restart=on-failure',unit)
  self.assertIn('PartOf=quickintosh-graphical-session.target',unit)
  self.assertIn('wait --session --timeout=10 org.freedesktop.impl.portal.desktop.hyprland',unit)
 def test_failed_nvidia_session_keeps_exit_status_and_cleans_up_offline(self):
  a=mod.Activation(self.home,'arch')
  gpu=self.base/'gpu';(gpu/'bin').mkdir(parents=True)
  (gpu/'bin/nixGLNvidia-590.00').touch()
  a.activate(self.bundle,gpu)
  env={'XDG_RUNTIME_DIR':str(self.base),'HYPRLAND_INSTANCE_SIGNATURE':'previous-login'}
  def cleanup(cmd,**kwargs):
   return subprocess.CompletedProcess(cmd,1 if cmd[-1]=='leave' else 0)
  with patch.object(launcher,'STATE',a.state),patch.object(launcher,'ROOT',a.root),patch.object(launcher,'HOME',self.home),patch.dict(os.environ,env,clear=True),patch.object(launcher,'ensure_user_bus'),patch.object(subprocess,'call',return_value=42) as start,patch.object(subprocess,'run',side_effect=cleanup) as run,patch('sys.stderr') as err:
   self.assertEqual(launcher.main(['quickintosh-session']),42)
   self.assertEqual(Path(start.call_args.args[0][0]).name,'nixGLNvidia-590.00')
   self.assertNotIn('HYPRLAND_INSTANCE_SIGNATURE',start.call_args.kwargs['env'])
   stop=next(c for c in run.call_args_list if c.args[0][-1]=='stop')
   self.assertNotIn('HYPRLAND_INSTANCE_SIGNATURE',stop.kwargs['env'])
   self.assertIn('status 42',str(err.write.call_args_list))
   self.assertEqual(run.call_args_list[-1].args[0][-1],'quickintosh-graphical-session.target')
 def test_every_graphics_choice_builds_the_same_pure_wrapper(self):
  for choice in ('mesa','nvidia'):
   with patch.object(mod.subprocess,'run') as run:
    mod.build_and_activate(unittest.mock.Mock(),self.base,unittest.mock.Mock(bundle=self.bundle,graphics=choice))
   command=run.call_args.args[0]
   self.assertIn(str(mod.REPO)+'#arch-mesa',command)
   self.assertNotIn('--impure',command)
 def test_session_target_before_portal_activation(self):
  a=mod.Activation(self.home,'nixos');a.activate(self.bundle)
  target=self.home/'.config/systemd/user/quickintosh-graphical-session.target'
  self.assertIn('BindsTo=graphical-session.target',target.read_text())
  with patch.object(launcher,'STATE',a.state),patch.object(launcher,'HOME',self.home),patch.dict(os.environ,QUICKINTOSH_SESSION='1',XDG_CONFIG_HOME=str(self.home/'.config')),patch.object(subprocess,'run',return_value=subprocess.CompletedProcess([],0)) as run,patch.object(subprocess,'Popen'):
   launcher.main(['quickintosh-session-ready'])
   calls=[call.args[0][-1] for call in run.call_args_list]
   self.assertLess(calls.index(target.name),calls.index('xdg-desktop-portal.service'))
 def test_repair_missing_session_target_before_reload(self):
  a=mod.Activation(self.home,'arch');a.activate(self.bundle)
  target=self.home/'.config/systemd/user/quickintosh-graphical-session.target'
  target.unlink()
  def run(cmd,**kwargs):
   if cmd[-1]=='daemon-reload':
    self.assertEqual(target.read_text(),mod.GRAPHICAL_TARGET)
    self.assertTrue(kwargs['check'])
   return subprocess.CompletedProcess(cmd,0)
  with patch.object(launcher,'STATE',a.state),patch.object(launcher,'HOME',self.home),patch.dict(os.environ,QUICKINTOSH_SESSION='1',XDG_CONFIG_HOME=str(self.home/'.config')),patch.object(subprocess,'run',side_effect=run),patch.object(subprocess,'Popen'):
   launcher.main(['quickintosh-session-ready'])
   self.assertEqual(target.read_text(),mod.GRAPHICAL_TARGET)
   target.write_text('custom')
   launcher.ensure_session_target()
   self.assertEqual(target.read_text(),'custom')
   target.unlink()
   target.symlink_to('/dev/null')
   launcher.ensure_session_target()
   self.assertTrue(target.is_symlink())
 def test_finder_dbus_after_hyprland_overwrites_desktop(self):
  (self.bundle/'runtime/bin/quickintosh-finder').touch()
  a=mod.Activation(self.home,'nixos');a.activate(self.bundle)
  service=['quickintosh-finder','--gapplication-service']
  env={'XDG_SESSION_DESKTOP':'Hyprland','WAYLAND_DISPLAY':'wayland-test','XDG_RUNTIME_DIR':str(self.base)}
  with patch.object(launcher,'STATE',a.state),patch.dict(os.environ,env,clear=True),patch.object(os,'execvpe') as execute:
   with self.assertRaises(RuntimeError):launcher.main(service)
   with (self.base/'quickintosh-session.lock').open('a') as lock:
    fcntl.flock(lock,fcntl.LOCK_EX)
    launcher.main(service)
    self.assertEqual(execute.call_args.args[1],[str(self.bundle/'runtime/bin/quickintosh-finder'),service[1]])
    for command in [['quickintosh'],['quickintosh-finder'],service+['--new-window']]:
     with self.assertRaises(RuntimeError):launcher.main(command)
   with self.assertRaises(RuntimeError):launcher.main(service)
   execute.assert_called_once()
 def test_private_config_and_roundtrip_backup(self):
  old=self.home/'.local/bin/quickintosh';old.parent.mkdir(parents=True);old.write_text('existing\n')
  hypr=self.home/'.config/hypr/hyprland.conf';hypr.parent.mkdir(parents=True);hypr.write_text('do not change')
  a=mod.Activation(self.home);a.activate(self.bundle)
  config=(self.home/'.config/quickintosh/hypr/hyprland.lua').read_text()
  self.assertNotIn('/run/current-system',config);self.assertNotIn('/home/demo',config)
  self.assertIn('dofile("'+str(self.home)+'/.config/quickintosh/hypr/remember-floating.lua")',config)
  self.assertEqual(hypr.read_text(),'do not change');self.assertTrue((a.root/'bin/quickintosh').exists())
  self.assertIn(str(a.root/'scripts/other.sh'),(a.root/'scripts/test.sh').read_text())
  self.assertNotIn('/run/current-system',(a.root/'scripts/test.sh').read_text())
  a.uninstall();self.assertEqual(old.read_text(),'existing\n');self.assertEqual(hypr.read_text(),'do not change')
 def test_emoji_font_preference_roundtrip(self):
  fonts=self.bundle/'runtime/share/fonts/truetype/apple-color-emoji';fonts.mkdir(parents=True)
  (fonts/'AppleColorEmoji.ttf').write_bytes(b'font-fixture')
  path=self.home/'.config/fontconfig/conf.d/56-quickintosh-emoji.conf';path.parent.mkdir(parents=True);path.write_text('<fontconfig/>')
  install=mod.Activation(self.home);install.activate(self.bundle)
  self.assertIn('Apple Color Emoji',path.read_text());self.assertIn(str(fonts),path.read_text())
  install.uninstall();self.assertEqual(path.read_text(),'<fontconfig/>')
 def test_official_discord_repair_installed_automatically_and_restored(self):
  import shutil
  payload=self.bundle/'discord-repair';payload.mkdir()
  for name in ('guard.py','install-clients.py','main-hook.cjs','electron-menu.cjs','discord-bridge.js'):
   shutil.copy2(ROOT/'modules/quickintosh/voice'/name,payload/name)
  shutil.copytree(ROOT/'modules/quickintosh/voice/systemd',payload/'systemd')
  old=self.home/'.local/bin/quickintosh-discord-watch';old.parent.mkdir(parents=True);old.write_text('previous watcher')
  a=mod.Activation(self.home);a.activate(self.bundle)
  self.assertIn('QI_DISCORD_WATCH_OWNER=1',old.read_text())
  self.assertEqual((a.root/'discord-repair/discord-bridge.js').read_bytes(),(payload/'discord-bridge.js').read_bytes())
  for target in ('default.target','graphical-session.target'):
   self.assertIn('Wants=quickintosh-discord-watch.service',(self.home/'.config/systemd/user'/(target+'.d')/'quickintosh-discord.conf').read_text())
  self.assertIn('ExecStart=%h/.local/bin/quickintosh-discord-watch',(self.home/'.config/systemd/user/quickintosh-discord-watch.service').read_text())
  mod.Activation(self.home).activate(self.bundle)
  a=mod.Activation(self.home);a.uninstall();self.assertEqual(old.read_text(),'previous watcher')
  self.assertFalse((self.home/'.config/systemd/user/default.target.d/quickintosh-discord.conf').exists())
 def test_modified_file_not_deleted(self):
  a=mod.Activation(self.home);a.activate(self.bundle)
  file=self.home/'.local/bin/quickintosh';file.write_text('my edit')
  a.uninstall();self.assertEqual(file.read_text(),'my edit')
 def test_unchanged_managed_files_are_not_rewritten(self):
  a=mod.Activation(self.home,'nixos')
  path=a.root/'bin/tool';a.put(path,'payload',True)
  with patch.object(a,'save') as save:
   a.put(path,'payload',True);save.assert_not_called()
   path.chmod(0o644);a.put(path,'payload',True);save.assert_called_once()
  self.assertTrue(os.access(path,os.X_OK))
  other=self.home/'external';path.rename(other);path.symlink_to(other)
  with self.assertRaisesRegex(ValueError,'edited'):a.put(path,'new',True)
  self.assertEqual(other.read_text(),'payload')
 def test_reinstall_preserves_original_backup(self):
  old=self.home/'.local/bin/quickintosh';old.parent.mkdir(parents=True);old.write_text('original')
  mod.Activation(self.home).activate(self.bundle);mod.Activation(self.home).activate(self.bundle)
  mod.Activation(self.home).uninstall();self.assertEqual(old.read_text(),'original')
 def test_failed_activation_rolls_back(self):
  a=mod.Activation(self.home);original=a.put
  def fail(path,*args,**kwargs):
   if path.name=='launcher.py':raise ValueError('simulated failure')
   return original(path,*args,**kwargs)
  with patch.object(a,'put',side_effect=fail),self.assertRaises(ValueError):a.activate(self.bundle)
  self.assertFalse((self.home/'.config/quickintosh/hypr/hyprland.lua').exists())
  self.assertEqual(json.loads(a.record.read_text())['files'],{})
 def test_runtime_cleans_foreign_qt_and_keeps_host_apps(self):
  with patch.dict(os.environ,{'QT_PLUGIN_PATH':'/host/qt','PATH':'/usr/bin:/bin'}):env=launcher.environment(self.bundle)
  self.assertNotIn('QT_PLUGIN_PATH',env);self.assertIn('/usr/bin:/bin',env['PATH'])
  self.assertEqual(env['QUICKINTOSH_PLATFORM'],'arch')
 def test_gui_cannot_start_inside_another_session(self):
  a=mod.Activation(self.home);a.activate(self.bundle)
  with patch.object(launcher,'STATE',a.state),patch.dict(os.environ,{'QUICKINTOSH_SESSION':'','XDG_CURRENT_DESKTOP':'OtherDesktop'}):
   with self.assertRaises(RuntimeError):launcher.main(['quickintosh'])
   with self.assertRaises(RuntimeError):launcher.main(['rice-shell','switch','quickintosh'])
 def test_graphics_missing_fails_explicitly(self):
  with self.assertRaises(RuntimeError):launcher.graphics_command(['test'],{'graphics':str(self.bundle)})
class Pam(unittest.TestCase):
 def test_all_lua_bound_scripts_are_versioned(self):
  import re
  helpers=set()
  for path in (ROOT/'modules/hyprland-lua').glob('*.lua'):
   helpers.update(re.findall(r'/home/pg/scripts/([A-Za-z0-9_.-]+)',path.read_text()))
  self.assertTrue(helpers)
  missing=[name for name in helpers if not (ROOT/'modules/infinite-desktop'/name).is_file()]
  self.assertEqual(missing,[])
 def test_host_modules_absolute_and_includes_preserved(self):
  spec=importlib.util.spec_from_file_location('pam_setup',ROOT/'arch/pam_setup.py');pam=importlib.util.module_from_spec(spec);spec.loader.exec_module(pam)
  with tempfile.TemporaryDirectory() as d:
   base=Path(d);modules=base/'modules';modules.mkdir()
   (modules/'pam_unix.so').touch();(modules/'pam_deny.so').touch()
   (base/'system-auth').write_text('auth [success=1 default=bad] pam_unix.so try_first_pass\naccount include child\n')
   (base/'child').write_text('account required pam_deny.so\n')
   result=pam.build_policies(base,modules)
   self.assertIn(str(modules/'pam_unix.so'),result['quickintosh-system-auth'])
   self.assertIn('account include quickintosh-child',result['quickintosh-system-auth'])
   self.assertIn('[success=1 default=bad]',result['quickintosh-system-auth'])
if __name__=='__main__':unittest.main()

