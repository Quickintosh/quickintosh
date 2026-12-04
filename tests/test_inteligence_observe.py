import json,os,pathlib,subprocess,sys,tempfile,unittest
SCRIPT=pathlib.Path(__file__).resolve().parents[1]/'modules/quickintosh/intelligence/harness/observe.py'
class ObserveTest(unittest.TestCase):
 def test_xdg_folder_count_is_exact_and_ignores_hidden_items(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=pathlib.Path(tmp);home=root/'home';home.mkdir();desk=home/'Minha Mesa';desk.mkdir();config=home/'.config';config.mkdir();state=root/'state';state.mkdir()
   (state/'features.json').write_text(json.dumps({'agentEnabled':True}));(config/'user-dirs.dirs').write_text('XDG_DESKTOP_DIR="$HOME/Minha Mesa"\n')
   for name in ['a.txt','b.png','.hidden']:(desk/name).touch()
   (desk/'folder').mkdir();(desk/'link').symlink_to(desk/'a.txt')
   env={**os.environ,'HOME':str(home),'XDG_CONFIG_HOME':str(config),'QUICKINTOSH_INTELLIGENCE_STATE':str(state)}
   result=subprocess.run([sys.executable,str(SCRIPT)],input=json.dumps({'kind':'directory','folder':'desktop'}),text=True,capture_output=True,env=env,check=True);v=json.loads(result.stdout)
   self.assertEqual((v['files'],v['directories'],v['total']),(3,1,4));self.assertNotIn('a.txt',result.stdout)
   bad=subprocess.run([sys.executable,str(SCRIPT)],input=json.dumps({'kind':'directory','folder':'../../'}),text=True,capture_output=True,env=env);self.assertNotEqual(bad.returncode,0)
   (state/'features.json').write_text('{}');disabled=subprocess.run([sys.executable,str(SCRIPT)],input=json.dumps({'kind':'directory','folder':'desktop'}),text=True,capture_output=True,env=env);self.assertNotEqual(disabled.returncode,0)
