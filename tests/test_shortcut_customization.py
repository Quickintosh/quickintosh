from pathlib import Path
import importlib.util,json,os,tempfile,unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('settings',ROOT/'modules/quickintosh/settings/backend.py');backend=importlib.util.module_from_spec(spec);spec.loader.exec_module(backend)
class Shortcuts(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
  self.env=patch.dict(os.environ,{'XDG_CONFIG_HOME':str(self.root),'QUICKINTOSH_ISOLATED':'0'});self.env.start()
  (self.root/'hypr').mkdir();(self.root/'hypr/quickintosh-shortcut-defaults.tsv').write_text('Close window\tSUPER + Q\nDefault browser\tSUPER + H\n')
  self.binds=[dict(description='Close window',dispatcher='HL.Dispatcher(close)',modmask=64,key='Q'),dict(description='Default browser',dispatcher='HL.Dispatcher(exec_cmd)',modmask=64,key='H')]
  self.calls=[]
  def run(args,**kwargs):
   self.calls.append(args)
   if args==['hyprctl','binds','-j']:return json.dumps(self.binds)
   return 'ok'
  self.mock=patch.object(backend,'run',run);self.mock.start()
 def tearDown(self):self.mock.stop();self.env.stop();self.tmp.cleanup()
 def test_unassigned_stage_manager_can_be_set_and_reset(self):
  with (self.root/'hypr/quickintosh-shortcut-defaults.tsv').open('a') as out:
   out.write('Stage Manager\t\n')
  backend.save_shortcut({'label':'Stage Manager','value':'Super+F9'})
  self.assertEqual(backend.shortcut_overrides()['Stage Manager'],'SUPER + F9')
  backend.save_shortcut({'reset':True,'label':'Stage Manager'})
  self.assertNotIn('Stage Manager',backend.shortcut_overrides())
 def test_native_window_actions_are_editable(self):
  result=backend.shortcuts_info();self.assertTrue(all(r['editable'] for r in result['items']))
 def test_individual_reset_preserves_other_changes(self):
  backend.save_shortcut({'label':'Close window','value':'Super+W'})
  backend.save_shortcut({'label':'Default browser','value':'Super+B'})
  backend.save_shortcut({'reset':True,'label':'Close window'})
  self.assertEqual(backend.shortcut_overrides(),{'Default browser':'SUPER + B'})
 def test_swap_checks_both_owners(self):
  backend.save_shortcut(dict(label='Close window',value='Super+H',swap='Default browser'))
  self.assertEqual(backend.shortcut_overrides(),{'Close window':'SUPER + H','Default browser':'SUPER + Q'})
  with self.assertRaises(ValueError):
   backend.save_shortcut(dict(label='Close window',value='Super+N',swap='Default browser'))
 def test_conflict_preserves_file(self):
  with self.assertRaises(ValueError):backend.save_shortcut({'label':'Close window','value':'Super+H'})
  self.assertFalse(backend.shortcut_path().exists())
 def test_failed_reload_restores_previous(self):
  backend.save_shortcut({'label':'Close window','value':'Super+W'})
  calls=0
  def run(args,**kw):
   nonlocal calls
   if args[1]=='binds':return json.dumps(self.binds)
   calls+=1
   if calls==1:raise RuntimeError('reload failed')
   return 'ok'
  with patch.object(backend,'run',run),self.assertRaises(RuntimeError):backend.save_shortcut({'reset':True,'label':'Close window'})
  self.assertIn('Close window',backend.shortcut_overrides())
 def test_reset_unknown_is_rejected(self):
  with self.assertRaises(ValueError):backend.save_shortcut({'reset':True,'label':'fake'})
 def test_profile_switch_preserves_custom_overrides(self):
  backend.save_shortcut({'label':'Close window','value':'Super+J'})
  backend.set_keyboard_profile('legacy')
  self.assertEqual(backend.keyboard_profile(),'legacy')
  self.assertEqual(backend.shortcut_overrides(),{'Close window':'SUPER + J'})
  backend.set_keyboard_profile('macos')
  self.assertEqual(backend.keyboard_profile(),'macos')
 def test_profile_recovers_from_transient_ipc_failure(self):
  with patch.object(backend,'run',side_effect=[RuntimeError('disconnected'),'ok',json.dumps(self.binds)]):
   result=backend.set_keyboard_profile('macos')
  self.assertEqual(result['profile'],'macos')
 def test_missing_bridge_reports_translatable_message_and_restores_profile(self):
  backend.set_keyboard_profile('legacy')
  with patch.object(backend,'run',side_effect=RuntimeError('missing shortcut bridge')):
   with self.assertRaisesRegex(RuntimeError,'The shortcut service is unavailable'):
    backend.set_keyboard_profile('macos')
  self.assertEqual(backend.keyboard_profile(),'legacy')
 def test_profile_failure_restores_previous(self):
  backend.set_keyboard_profile('legacy')
  with patch.object(backend,'run',side_effect=RuntimeError('reload failed')):
   with self.assertRaises(RuntimeError):backend.set_keyboard_profile('macos')
  self.assertEqual(backend.keyboard_profile(),'legacy')
 def test_default_is_macos_and_profile_never_reloads_compositor(self):
  self.assertEqual(backend.keyboard_profile(),'macos')
  backend.set_keyboard_profile('macos')
  self.assertFalse(any(command[:2]==['hyprctl','reload'] for command in self.calls))
  self.assertTrue(any('_quickintoshReloadBindings' in ' '.join(command) for command in self.calls))
 def test_invalid_profile_is_rejected(self):
  with self.assertRaises(ValueError):backend.set_keyboard_profile('other')


if __name__=='__main__':unittest.main()
