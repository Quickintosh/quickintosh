import unittest,tempfile,os,json,time,importlib.util,sys
from pathlib import Path
from unittest.mock import patch
SOURCE=Path(__file__).resolve().parents[1]/'modules/quickintosh/intelligence/harness/desktop_mcp.py'
class Desktop(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
  self.env=patch.dict(os.environ,{'QUICKINTOSH_INTELLIGENCE_STATE':str(self.root),'QUICKINTOSH_INTELLIGENCE_RUNTIME':str(self.root),'QUICKINTOSH_DESKTOP_TASK':'private-test'});self.env.start()
  spec=importlib.util.spec_from_file_location('private_desktop',SOURCE);self.mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.mod)
  self.write('features.json',{'screen':False,'control':False,'systemAudio':False});self.write('desktop-grant.json',{'token':'private-test','expires':time.time()+60,'ownerPid':os.getpid()});self.write('popup-state.json',{'visible':True,'pid':os.getpid()})
 def write(self,name,value):(self.root/name).write_text(json.dumps(value))
 def tearDown(self):self.env.stop();self.tmp.cleanup()
 def test_denied_without_explicit_capability(self):
  for name,args in [('screen',{}),('click',{'x':1,'y':1}),('system_audio',{})]:
   with patch.object(self.mod,'run') as run:
    with self.assertRaises(PermissionError):self.mod.call(name,args)
    run.assert_not_called()
 def test_hidden_and_expired_stop_all_control(self):
  self.write('features.json',{'control':True});self.write('popup-state.json',{'visible':False})
  with self.assertRaises(PermissionError):self.mod.call('key',{'chord':'ctrl+c'})
  self.write('popup-state.json',{'visible':True,'pid':os.getpid()});self.write('desktop-grant.json',{'token':'private-test','expires':time.time()-1,'ownerPid':os.getpid()})
  with self.assertRaises(PermissionError):self.mod.call('key',{'chord':'ctrl+c'})
 def test_literal_typing_cannot_inject_dotool_commands(self):
  self.write('features.json',{'control':True})
  with patch.object(self.mod,'input_events') as send:
   self.mod.call('type',{'text':'hello\nkey ctrl+q'})
   self.assertEqual(send.call_args.args[0],'type hello\nkey Return\ntype key ctrl+q\n')
  with self.assertRaises(ValueError):self.mod.call('key',{'chord':'ctrl+c\nkey q'})
 def test_explicit_background_control_requires_a_live_task_owner(self):
  self.write('features.json',{'control':True,'backgroundDesktop':True});self.write('popup-state.json',{'visible':False})
  with patch.object(self.mod,'input_events') as send:
   self.mod.call('key',{'chord':'ctrl+c'});send.assert_called_once()
  self.write('desktop-grant.json',{'token':'private-test','expires':0,'ownerPid':999999999})
  with self.assertRaises(PermissionError):self.mod.call('key',{'chord':'ctrl+c'})
 def test_scaled_capture_and_rate_limit(self):
  self.write('features.json',{'screen':True,'screenWidth':1280,'screenFps':1})
  with patch.object(self.mod,'run',side_effect=[json.dumps([{'x':0,'y':0,'width':2560,'height':1440,'scale':1}]).encode(),b'jpeg']) as run:
   result=self.mod.call('screen',{});self.assertEqual(result[1]['mimeType'],'image/jpeg');self.assertIn('0.5',run.call_args.args[0])
   with self.assertRaises(ValueError):self.mod.call('screen',{})
if __name__=='__main__':unittest.main()
