"""Verify notification workspace routing without changing the user's compositor."""
import importlib.util,sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'shell/src/tahoedock'))
spec=importlib.util.spec_from_file_location('notification_navigation',ROOT/'shell/src/tahoedock/window_navigation.py');nav=importlib.util.module_from_spec(spec);spec.loader.exec_module(nav)

class Navigation(unittest.TestCase):
 def navigate(self,workspace,visible='',active=1,shown_elsewhere=False,address='0xabc'):
  calls=[];monitors=[{'focused':True,'activeWorkspace':{'id':active},'specialWorkspace':{'name':visible}}]
  if shown_elsewhere:monitors.append({'focused':False,'specialWorkspace':{'name':workspace['name']}})
  def query(kind):return [{'address':'0xabc','workspace':workspace}] if kind=='clients' else monitors
  with patch.object(nav,'query',side_effect=query),patch.object(nav,'toggle',side_effect=lambda name:calls.append(('toggle',name))),patch.object(nav,'dispatch',side_effect=lambda expression:calls.append(('dispatch',expression))):
   nav.focus_window(address)
  return calls
 def test_native_quickshell_address_without_prefix_is_canonicalized(self):
  self.assertEqual(self.navigate({'id':2,'name':'2'},address='aBc'),[('dispatch','hl.dsp.focus({workspace=2})'),('dispatch','hl.dsp.focus({window="address:0xabc"})')])
 def test_empty_origin_superworkspace_does_not_need_an_active_window(self):
  # Only the destination client exists; the origin has no focused window.
  self.assertEqual(self.navigate({'id':1,'name':'1'},visible='special:public',address='abc'),[('toggle','public'),('dispatch','hl.dsp.focus({window="address:0xabc"})')])
  self.assertEqual(self.navigate({'id':-4,'name':'special:left'},visible='special:public',address='abc'),[('toggle','left'),('dispatch','hl.dsp.focus({window="address:0xabc"})')])
 def test_above_workspace_uses_its_existing_directional_toggle_before_focus(self):
  for name in ['public','special','left','right']:
   with self.subTest(name=name):
    self.assertEqual(self.navigate({'id':-3,'name':'special:'+name}),[('toggle',name),('dispatch','hl.dsp.focus({window="address:0xabc"})')])
 def test_standard_workspace_switch_has_no_superworkspace_animation(self):
  self.assertEqual(self.navigate({'id':2,'name':'2'}),[('dispatch','hl.dsp.focus({workspace=2})'),('dispatch','hl.dsp.focus({window="address:0xabc"})')])
 def test_current_standard_workspace_only_focuses_the_application(self):
  self.assertEqual(self.navigate({'id':1,'name':'1'}),[('dispatch','hl.dsp.focus({window="address:0xabc"})')])
 def test_return_to_standard_closes_the_visible_superworkspace_with_its_policy(self):
  self.assertEqual(self.navigate({'id':1,'name':'1'},visible='special:public'),[('toggle','public'),('dispatch','hl.dsp.focus({window="address:0xabc"})')])
 def test_already_open_destination_is_never_toggled_closed(self):
  for elsewhere in [False,True]:
   self.assertEqual(self.navigate({'id':-3,'name':'special:public'},visible='' if elsewhere else 'special:public',shown_elsewhere=elsewhere),[('dispatch','hl.dsp.focus({window="address:0xabc"})')])
 def test_switch_between_special_workspaces_delegates_to_shared_transition(self):
  self.assertEqual(self.navigate({'id':-3,'name':'special:public'},visible='special:left')[0],('toggle','public'))
 def test_closed_window_and_invalid_address_do_not_navigate(self):
  with patch.object(nav,'query',return_value=[]),patch.object(nav,'dispatch') as dispatch,patch.object(nav,'toggle') as toggle:
   for address in ['0xabc','0x','0xabc;bad']:
    with self.assertRaises(ValueError):nav.focus_window(address)
   dispatch.assert_not_called();toggle.assert_not_called()

if __name__=='__main__':unittest.main()
