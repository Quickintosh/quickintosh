"""Menubar dispatch is addressed, checked, bounded and never shell-interpolated."""
from pathlib import Path
import importlib.util,subprocess,unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('actions',ROOT/'modules/quickintosh/menu-actions/backend.py');a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
class MenuActions(unittest.TestCase):
 def target(self):return {'address':'0xabc','pid':42}
 def test_shortcut_focuses_and_validates_original_client(self):
  calls=[]
  def ctl(*args):
   calls.append(args)
   if args[0]=='clients':return '[{"address":"0xabc","pid":42}]'
   if args[0]=='activewindow':return '{"address":"0xabc","pid":42}'
   return 'ok'
  with patch.object(a,'ctl',side_effect=ctl):self.assertTrue(a.reply({'token':2,'kind':'shortcut','target':self.target(),'steps':[{'mods':'CTRL SHIFT','key':'T'}]})['ok'])
  self.assertIn('address:0xabc',calls[1][1]);self.assertTrue('send_shortcut' in calls[-1][1]);self.assertIn('CTRL + SHIFT',calls[-1][1])
 def test_kitty_terminal_actions_use_actual_default_bindings_and_exact_target(self):
  for action,key in [('copy','C'),('paste','V'),('search','slash'),('zoom-in','equal'),('zoom-out','minus'),('zoom-reset','BackSpace'),('fullscreen','F11')]:
   calls=[]
   def ctl(*args):
    calls.append(args)
    if args[0]=='clients':return '[{"address":"0xabc","pid":42,"class":"kitty"}]'
    if args[0]=='activewindow':return '{"address":"0xabc","pid":42}'
    return 'ok'
   with patch.object(a,'ctl',side_effect=ctl):
    result=a.reply({'kind':'shortcut','target':self.target(),'terminalAction':action,'steps':[{'mods':'CTRL','key':'X'}]})
   self.assertTrue(result['ok'],result)
   self.assertIn('key="'+(key.lower() if len(key)==1 else key)+'"',calls[-1][1]);self.assertIn('CTRL + SHIFT',calls[-1][1]);self.assertIn('window="address:0xabc"',calls[-1][1])
 def test_window_zoom_maximizes_exact_client_without_fullscreen(self):
  calls=[]
  def ctl(*args):
   calls.append(args)
   if args[0]=='clients':return '[{"address":"0xabc","pid":42}]'
   return 'ok'
  with patch.object(a,'ctl',side_effect=ctl):self.assertTrue(a.reply({'kind':'window','target':self.target(),'action':'maximize'})['ok'])
  self.assertIn('mode="maximized"',calls[-1][1]);self.assertIn('address:0xabc',calls[-1][1])
 def test_reused_address_does_not_target_another_process(self):
  with patch.object(a,'ctl',return_value='[{"address":"0xabc","pid":99}]') as ctl:
   result=a.reply({'kind':'shortcut','target':self.target(),'steps':[{'mods':'CTRL','key':'W'}]})
  self.assertFalse(result['ok']);self.assertEqual(ctl.call_count,1)
 def test_focus_change_cancels_without_typing_into_new_client(self):
  def ctl(*args):
   if args[0]=='clients':return '[{"address":"0xabc","pid":42}]'
   if args[0]=='activewindow':return '{"address":"0xdef","pid":99}'
   self.assertNotIn('send_shortcut',args[1]);return 'ok'
  with patch.object(a,'ctl',side_effect=ctl),patch.object(a.time,'sleep'):self.assertFalse(a.reply({'kind':'shortcut','target':self.target(),'steps':[{'mods':'CTRL','key':'V'}]})['ok'])
 def test_invalid_modifier_key_cannot_inject_lua(self):
  with patch.object(a,'ctl') as ctl:
   for step in [{'mods':'CTRL;quit','key':'T'},{'mods':'CTRL','key':'\"});os.exit()'}]:
    self.assertFalse(a.reply({'kind':'shortcut','target':self.target(),'steps':[step]})['ok'])
   ctl.assert_not_called()
 def test_command_arguments_remain_literal(self):
  with patch.object(a,'launch',return_value=None) as run:
   self.assertTrue(a.reply({'kind':'command','argv':['xdg-open','https://example.invalid/?q=$(do-not-run)']})['ok'])
   self.assertEqual(run.call_args.args[0][1],'https://example.invalid/?q=$(do-not-run)')
 def test_failure_and_timeout_have_localizable_results(self):
  for error,message in [(FileNotFoundError(),'The required application is not installed'),(subprocess.TimeoutExpired(['xdg-open'],12),'The action timed out')]:
   with patch.object(a,'launch',side_effect=error):
    result=a.reply({'token':3,'kind':'command','argv':['xdg-open','https://example.invalid']});self.assertFalse(result['ok']);self.assertEqual(result['error'],message);self.assertEqual(result['token'],3)
 def test_platform_user_directory_is_resolved_without_guessing_english_name(self):
  import tempfile
  with tempfile.TemporaryDirectory() as tmp:
   directory=Path(tmp)/'Documentos';directory.mkdir()
   with patch.object(a,'run',return_value=str(directory)+'\n') as run,patch.object(a,'launch') as launch:
    self.assertTrue(a.reply({'kind':'location','directory':'DOCUMENTS'})['ok'])
    self.assertEqual(run.call_args_list[0].args[0],['xdg-user-dir','DOCUMENTS'])
    self.assertEqual(launch.call_args.args[0],['rice-file-manager',str(directory)])
 def test_long_running_gui_is_not_killed_by_launch_timeout(self):
  with patch.object(a.subprocess,'Popen') as process:
   process.return_value.wait.side_effect=subprocess.TimeoutExpired(['rice-file-manager'],.25)
   process.return_value.poll.return_value=None
   a.launch(['rice-file-manager'])
   process.return_value.kill.assert_not_called()
   self.assertIn(process.return_value,a.detached)
   process.return_value.poll.return_value=0;a.reap_detached()
   self.assertNotIn(process.return_value,a.detached)
 def test_help_routes_are_web_documents_not_unhandled_help_scheme(self):
  source=(ROOT/'modules/quickintosh/menu-actions/integrate.py').read_text();self.assertIn('https://github.com/Quickintosh/quickintosh/tree/main/modules/quickintosh/finder',source);self.assertIn('https://github.com/Quickintosh/quickintosh',source)
if __name__=='__main__':unittest.main()
