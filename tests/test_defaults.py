import json,os,subprocess,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class Defaults(unittest.TestCase):
 def test_seed_preserves_existing_preferences(self):
  with tempfile.TemporaryDirectory() as directory:
   env=dict(os.environ,HOME=directory)
   command=['python3',str(ROOT/'scripts/setup-defaults.py'),str(ROOT/'defaults'),'/example.jpg']
   subprocess.run(command,env=env,check=True)
   path=Path(directory)/'.config/quickintosh/shell-config.json'
   value=json.loads(path.read_text());self.assertEqual(value['wallpaper']['path'],'/example.jpg')
   self.assertEqual(value['capture']['directory'],'~/Desktop')
   self.assertFalse(value['capture']['autoSave'])
   self.assertTrue(value['dockAppearance']['showRecentFiles'])
   self.assertEqual(value['dockAppearance']['iconSize'],40)
   self.assertEqual(value['topbar']['logoType'], 'mac')
   self.assertFalse(value['topbar']['volumeVisible'])
   self.assertFalse(value['topbar']['trayOnArrowOnly'])
   self.assertEqual(value['appearance']['iconAppearance'],'auto')
   island=json.loads((path.parent/'rosa/island.json').read_text())['style']
   self.assertEqual(island['externalSurfaceMode'],'notch')
   self.assertEqual(island['voiceClient'],'auto')
   path.write_text('{"custom":true}');subprocess.run(command,env=env,check=True)
   self.assertEqual(json.loads(path.read_text()),{'custom':True})
 def test_widget_seed_is_visual_only_and_preserves_user_layout(self):
  import shutil
  with tempfile.TemporaryDirectory() as directory:
   home=Path(directory)
   source=home/'defaults'
   shutil.copytree(ROOT/'defaults',source)
   profile=ROOT/'profiles/current-desktop/profile.json'
   shutil.copy(profile,source/'appearance.json')
   command=['python3',str(ROOT/'scripts/setup-defaults.py'),str(source),'/example.jpg']
   env=dict(os.environ,HOME=directory,QUICKINTOSH_ISOLATED='1')
   path=home/'.config/quickintosh/core/widgets.json'
   subprocess.run(command,env=env,check=True)
   visual=json.loads(path.read_text())
   self.assertEqual(visual,json.loads(profile.read_text())['files'][str(path.relative_to(home))]['json'])
   self.assertFalse({'iconPositions','desktop','notifCenter'} & visual.keys())
   layout='{"desktop":[{"id":"personal","type":"clock"}],"iconPositions":[]}'
   path.write_text(layout)
   subprocess.run(command,env=env,check=True)
   self.assertEqual(path.read_text(),layout)

 def test_indicators_and_finder_migration(self):
  import runpy,sys
  from unittest.mock import patch
  with tempfile.TemporaryDirectory() as directory:
   home=Path(directory)
   with patch.dict(os.environ,HOME=directory),patch.object(sys,'argv',['setup',str(ROOT/'defaults'),'/example.jpg']):
    detect=runpy.run_path(str(ROOT/'scripts/setup-defaults.py'))['hardware_indicators']
   self.assertFalse(any(detect(home).values()))
   for folder in ['net/wlan0/wireless','bluetooth/hci0','power_supply/BAT0']:
    (home/folder).mkdir(parents=True)
   battery=home/'power_supply/BAT0'
   (battery/'type').write_text('Battery')
   self.assertTrue(all(detect(home).values()))
   (battery/'scope').write_text('Device')
   self.assertFalse(detect(home)['batteryVisible'])
   path=home/'.config/quickintosh/shell-config.json'
   path.write_text(path.read_text().replace('quickintosh-finder','lickintosh-finder'))
   subprocess.run([sys.executable,str(ROOT/'modules/quickintosh/bootstrap.py'),'/example.jpg'],env=dict(os.environ,HOME=directory),check=True)
   self.assertEqual(json.loads(path.read_text())['dock']['pinnedApps'][1]['cmd'],'quickintosh-finder')
if __name__=='__main__':unittest.main()
