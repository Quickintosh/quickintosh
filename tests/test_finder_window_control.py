"""Minimize one Finder window and restore its owning workspace without touching others."""
import importlib.util,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('finder_window_control',ROOT/'modules/quickintosh/finder/window_control.py');control=importlib.util.module_from_spec(spec);spec.loader.exec_module(control)
class FinderWindowControl(unittest.TestCase):
 def setUp(self):
  self.enterContext(patch.dict(control.os.environ,{"QUICKINTOSH_CLI":""}))
  self.enterContext(patch.object(control,"current_window_mode",return_value="tiled"))
 def client(self,address='0x123',title='Files',workspace=None):
  return dict(address=address,title=title,pid=123,**{'class':'org.gnome.Nautilus','workspace':workspace or {'id':3,'name':'3'}})
 def test_macos_minimize_keeps_the_client_mapped_for_the_genie(self):
  client=self.client()
  with patch.object(control,'current_window_mode',return_value='macos'),patch.object(control,'command',side_effect=[json.dumps([client]),json.dumps(client)]),patch.object(control.subprocess,'run') as ipc:
   with self.assertRaises(SystemExit) as result:control.remember(123,'Files','123-1')
   self.assertEqual(result.exception.code,10)
   self.assertEqual(ipc.call_args.args[0][-3:],['windowManager','minimize','0x123'])
 def test_managed_tiled_session_uses_shared_minimizer(self):
  with patch.dict(control.os.environ,{"QUICKINTOSH_CLI":"quickintosh"}),patch.object(control,"command",return_value=json.dumps([self.client()])),patch.object(control.subprocess,"run") as ipc:
   with self.assertRaises(SystemExit) as result:control.remember(123,"Files","123-1")
   self.assertEqual(result.exception.code,10)
   self.assertEqual(ipc.call_args.args[0][-3:],["windowManager","minimize","0x123"])
 def test_minimize_entry_point_uses_quickintosh_when_installed(self):
  client=self.client();other=self.client('0x456','Another folder')
  with patch.dict(control.os.environ,QUICKINTOSH_CLI='/installed/quickintosh'),patch.object(control,'command',side_effect=[json.dumps([client,other]),json.dumps(other)]),patch.object(control.subprocess,'run') as ipc,patch.object(control,'move') as legacy:
   control.minimize(123,'Files')
   self.assertEqual(ipc.call_args.args[0],['/installed/quickintosh','ipc','call','windowManager','minimize','0x123'])
   legacy.assert_not_called()
 def test_button_ignores_minimized_sibling_with_same_name(self):
  windows=[self.client(),self.client('0x456',workspace={'id':-3,'name':'special:hidden_qimin_200_2'})]
  with patch.dict(control.os.environ,QUICKINTOSH_CLI='quickintosh'),patch.object(control,'command',side_effect=[json.dumps(windows),'{}']),patch.object(control.subprocess,'run') as ipc:
   with self.assertRaises(SystemExit) as result:control.remember(123,'Files','123-3')
   self.assertEqual(result.exception.code,10)
   self.assertEqual(ipc.call_args.args[0][-1],'0x123')
 def test_green_targets_exact_pid_title_even_if_another_window_is_active(self):
  mine=self.client();other=self.client('0x456','Other');calls=[]
  def command(*args):
   calls.append(args)
   if args[0]=='clients':return json.dumps([mine,other])
   if args[0]=='activewindow':return json.dumps(other)
   return 'ok'
  with patch.object(control,'command',side_effect=command):control.maximize(123,'Files')
  self.assertIn('mode="maximized"',calls[-1][1]);self.assertIn('address:0x123',calls[-1][1]);self.assertNotIn('address:0x456',calls[-1][1])
 def test_green_rejects_ambiguous_same_title_and_reused_pid(self):
  clients=[self.client(),self.client('0x456')]
  with patch.object(control,'command',side_effect=[json.dumps(clients),'{}']):
   with self.assertRaises(ValueError):control.maximize(123,'Files')
  with patch.object(control,'command',side_effect=[json.dumps(clients),'{}']):
   with self.assertRaises(ValueError):control.maximize(999,'Files')
 def test_remember_and_inventory_keep_the_hidden_window_in_the_dock(self):
  with tempfile.TemporaryDirectory() as td:
   path=Path(td)/'state.json';client=self.client();client['size']=[900,700]
   with patch.object(control,'registry',return_value=path),patch.object(control,'command',side_effect=[json.dumps([client]),json.dumps(client)]):
    control.remember(123,'Files','123-1')
   with patch.object(control,'registry',return_value=path),patch.object(control.os,'kill'),patch.object(control,'command',return_value='[]'):
    clients=control.client_inventory();self.assertEqual(len(clients),1)
    self.assertEqual(clients[0]['address'],'finder-minimized:123-1');self.assertEqual(clients[0]['size'],[900,700])
    control.forget('123-1');self.assertEqual(control.client_inventory(),[])
 def test_remember_does_not_capture_a_different_focused_finder(self):
  with tempfile.TemporaryDirectory() as td:
   path=Path(td)/'state.json';target=self.client();other=self.client('0x456',title='Other folder')
   with patch.object(control,'registry',return_value=path),patch.object(control,'command',side_effect=[json.dumps([target,other]),json.dumps(other)]):control.remember(123,'Files','123-1')
   self.assertEqual(json.loads(path.read_text())['finder-minimized:123-1']['originalAddress'],'0x123')
 def test_restore_hidden_uses_application_action_and_original_workspace(self):
  with tempfile.TemporaryDirectory() as td:
   path=Path(td)/'state.json';record={'pid':123,'title':'Files','token':'123-1','session':control.os.environ.get('HYPRLAND_INSTANCE_SIGNATURE'),'workspace':{'id':3,'name':'3'},'size':[900,700],'originalAddress':'0x123'}
   path.write_text(json.dumps({'finder-minimized:123-1':record}))
   restored=self.client(address='0x456');commands=[]
   def command(*args):
    commands.append(args)
    if args[0]=='eval':return 'ok'
    return '[]' if len(commands)==1 else json.dumps([restored])
   with patch.object(control,'registry',return_value=path),patch.object(control.os,'kill'),patch.object(control,'command',side_effect=command),patch.object(control.subprocess,'run') as action:
    self.assertEqual(control.restore_hidden('finder-minimized:123-1'),'0x456')
    self.assertEqual(action.call_args.args[0],['gapplication','action','org.gnome.Nautilus','quickintosh-window','("restore","123-1")'])
    self.assertIn('workspace=3',commands[1][1]);self.assertEqual(json.loads(path.read_text()),{})
 def test_hidden_inventory_rejects_old_session_and_dead_process(self):
  with tempfile.TemporaryDirectory() as td:
   path=Path(td)/'state.json';path.write_text(json.dumps({'finder-minimized:123-1':{'session':'expired','pid':123}}))
   with patch.object(control,'registry',return_value=path),patch.object(control.os,'kill') as alive:
    self.assertEqual(control.hidden_records(),{});alive.assert_not_called()
   path.write_text(json.dumps({'finder-minimized:123-1':{'session':control.os.environ.get('HYPRLAND_INSTANCE_SIGNATURE'),'pid':123}}))
   with patch.object(control,'registry',return_value=path),patch.object(control.os,'kill',side_effect=ProcessLookupError):self.assertEqual(control.hidden_records(),{})
 def test_stale_session_retries_only_an_identified_compositor(self):
  import subprocess
  with patch.dict(control.os.environ,{'QUICKINTOSH_HYPRCTL':'/pinned/hyprctl','WAYLAND_DISPLAY':'wayland-2'}):
   with patch.object(control.subprocess,'check_output',side_effect=[subprocess.CalledProcessError(1,[]),json.dumps([{'instance':'fresh','wl_socket':'wayland-2'}]),'[]']) as run:
    self.assertEqual(control.command('clients','-j'),'[]')
    self.assertEqual(run.call_args.args[0][0],'/pinned/hyprctl')
    self.assertEqual(run.call_args.kwargs['env']['HYPRLAND_INSTANCE_SIGNATURE'],'fresh')
    self.assertEqual(control.os.environ['HYPRLAND_INSTANCE_SIGNATURE'],'fresh')
   with patch.object(control.subprocess,'check_output',side_effect=[subprocess.CalledProcessError(1,[]),json.dumps([{'instance':'a','wl_socket':'wayland-1'},{'instance':'b','wl_socket':'wayland-3'}])]):
    with self.assertRaises(RuntimeError):control.command('clients','-j')
 def test_minimize_selected_window_and_restore(self):
  with tempfile.TemporaryDirectory() as td:
   path=Path(td)/'state.json';clients=[self.client(),self.client('0x456')];moves=[]
   def command(*args):
    if args==('clients','-j'):return json.dumps(clients)
    if args==('activewindow','-j'):return json.dumps(clients[0])
    self.fail('Unexpected compositor command')
   with patch.object(control,'registry',return_value=path),patch.object(control,'command',side_effect=command),patch.object(control,'move',side_effect=lambda *args:moves.append(args)):
    control.minimize(123,'Files');self.assertEqual(moves,[('0x123','special:hidden_orggnomenautilus')]);self.assertEqual(json.loads(path.read_text())['0x123']['workspace'],3)
    self.assertTrue(control.restore_window(self.client(workspace={'id':-9,'name':'special:hidden_orggnomenautilus'})))
    self.assertEqual(moves[-1],('0x123',3));self.assertEqual(json.loads(path.read_text()),{})
 def test_native_title_mismatch_with_unique_owner(self):
  with tempfile.TemporaryDirectory() as td:
   path=Path(td)/'state.json';client=self.client(title='Arquivos')
   with patch.object(control,'registry',return_value=path),patch.object(control,'command',side_effect=[json.dumps([client]),json.dumps({})]),patch.object(control,'move') as move:
    control.minimize(123,'Files');move.assert_called_once_with('0x123','special:hidden_orggnomenautilus')
 def test_refuses_ambiguous_or_foreign_window(self):
  candidates=[self.client(),self.client('0x456')]
  with patch.object(control,'command',side_effect=[json.dumps(candidates),json.dumps({'address':'0x999'})]),patch.object(control,'move') as move:
   with self.assertRaises(ValueError):control.minimize(123,'Files')
   move.assert_not_called()
  with patch.object(control,'command',side_effect=[json.dumps(candidates),json.dumps({})]),patch.object(control,'move') as move:
   with self.assertRaises(ValueError):control.minimize(999,'Files')
   move.assert_not_called()
 def test_failed_move_does_not_leave_restore_entry(self):
  with tempfile.TemporaryDirectory() as td:
   path=Path(td)/'state.json';client=self.client()
   with patch.object(control,'registry',return_value=path),patch.object(control,'command',side_effect=[json.dumps([client]),json.dumps(client)]),patch.object(control,'move',side_effect=RuntimeError('compositor error')):
    with self.assertRaises(RuntimeError):control.minimize(123,'Files')
    self.assertEqual(json.loads(path.read_text()),{})
 def test_restores_original_special_workspace(self):
  with tempfile.TemporaryDirectory() as td:
   path=Path(td)/'state.json';path.write_text(json.dumps({'0x123':{'workspace':'special:public','pid':123,'session':control.os.environ.get('HYPRLAND_INSTANCE_SIGNATURE')}}))
   with patch.object(control,'registry',return_value=path),patch.object(control,'move') as move:
    control.restore_window(self.client(workspace={'id':-1,'name':'special:hidden_orggnomenautilus'}));move.assert_called_once_with('0x123','special:public')
 def test_stale_window_record_is_not_restored(self):
  with tempfile.TemporaryDirectory() as td:
   path=Path(td)/'state.json';path.write_text(json.dumps({'0x123':{'workspace':3,'pid':999,'session':control.os.environ.get('HYPRLAND_INSTANCE_SIGNATURE')}}))
   with patch.object(control,'registry',return_value=path),patch.object(control,'move') as move:
    control.restore_window(self.client(workspace={'id':-1,'name':'special:hidden_orggnomenautilus'}));move.assert_not_called()
    self.assertEqual(json.loads(path.read_text()),{})
if __name__=='__main__':unittest.main()
