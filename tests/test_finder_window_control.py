"""Minimize one Finder window and restore its owning workspace without touching others."""
import importlib.util,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('finder_window_control',ROOT/'modules/quickintosh/finder/window_control.py');control=importlib.util.module_from_spec(spec);spec.loader.exec_module(control)
class FinderWindowControl(unittest.TestCase):
 def client(self,address='0x123',title='Files',workspace=None):
  return dict(address=address,title=title,pid=123,**{'class':'org.gnome.Nautilus','workspace':workspace or {'id':3,'name':'3'}})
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
