"""Real GPU source fallbacks, unavailable readings and durable metric preferences."""
from pathlib import Path
from unittest import mock
import sys,tempfile,unittest,subprocess
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'shell/src/island-shelf'))
import gpu_stats
from backend import Shelf

class StatsMetrics(unittest.TestCase):
 def test_drm_multiple_adapters_and_invalid_readings(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp)
   for index,value in enumerate(['21','76','nan','-1','101','unknown']):
    path=root/f'card{index}/device';path.mkdir(parents=True);(path/'gpu_busy_percent').write_text(value)
   connector=root/'card0-DP-1/device';connector.mkdir(parents=True);(connector/'gpu_busy_percent').write_text('100')
   self.assertEqual(gpu_stats.sample(root,nvidia=False),dict(available=True,percent=76,devices=2))
 def test_missing_sensor_is_not_zero(self):
  with tempfile.TemporaryDirectory() as tmp:self.assertEqual(gpu_stats.sample(Path(tmp),nvidia=False),dict(available=False,percent=None,devices=0))
 def test_idle_zero_is_a_real_reading(self):
  with tempfile.TemporaryDirectory() as tmp:
   path=Path(tmp)/'card0/device';path.mkdir(parents=True);(path/'gpu_busy_percent').write_text('0')
   self.assertEqual(gpu_stats.sample(Path(tmp),nvidia=False),dict(available=True,percent=0,devices=1))
 def test_nvidia_fallback_and_timeout(self):
  with tempfile.TemporaryDirectory() as tmp,mock.patch.object(gpu_stats.shutil,'which',return_value='/usr/bin/nvidia-smi'),mock.patch.object(gpu_stats.subprocess,'run') as run:
   run.return_value=mock.Mock(stdout='24\n91\nN/A\n')
   self.assertEqual(gpu_stats.sample(Path(tmp)),dict(available=True,percent=91,devices=2));self.assertEqual(run.call_args.kwargs['timeout'],.8)
   run.side_effect=subprocess.TimeoutExpired('nvidia-smi',.8);self.assertIsNone(gpu_stats.sample(Path(tmp))['percent'])
 def test_drm_does_not_launch_nvidia(self):
  with tempfile.TemporaryDirectory() as tmp,mock.patch.object(gpu_stats.subprocess,'run') as run:
   path=Path(tmp)/'card0/device';path.mkdir(parents=True);(path/'gpu_busy_percent').write_text('50');gpu_stats.sample(Path(tmp));run.assert_not_called()
 def test_a_sleeping_gpu_is_idle_and_is_not_woken(self):
  def card(root,index,vendor,status,busy=None):
   path=root/f'card{index}/device';(path/'power').mkdir(parents=True);(path/'vendor').write_text(vendor+'\n');(path/'power/runtime_status').write_text(status+'\n')
   if busy is not None:(path/'gpu_busy_percent').write_text(busy)
   return path
  with tempfile.TemporaryDirectory() as tmp,mock.patch.object(gpu_stats.shutil,'which',return_value='/usr/bin/nvidia-smi'),mock.patch.object(gpu_stats.subprocess,'run') as run:
   root=Path(tmp);run.return_value=mock.Mock(stdout='37\n')
   card(root,0,'0x8086','active');sleeping=card(root,1,'0x10de','suspended')
   self.assertEqual(gpu_stats.sample(root),dict(available=True,percent=0,devices=1));run.assert_not_called()
   (sleeping/'power/runtime_status').write_text('active\n');self.assertEqual(gpu_stats.sample(root)['percent'],37);run.assert_called_once()
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);card(root,0,'0x1002','active','12');card(root,1,'0x1002','suspended','99')
   self.assertEqual(gpu_stats.sample(root),dict(available=True,percent=12,devices=2))
 def test_metric_selection_survives_restart_and_invalid_choice_is_rejected(self):
  with tempfile.TemporaryDirectory() as tmp:
   first=Shelf(tmp).handle({'action':'utilityPreferences','values':{'statsLeft':'network','statsRight':'disk','statsAll':True}})
   self.assertEqual(first['values']['statsLeft'],'network');self.assertEqual(Shelf(tmp).handle({'action':'utilityPreferences'})['values']['statsRight'],'disk');self.assertTrue(Shelf(tmp).handle({'action':'utilityPreferences'})['values']['statsAll'])
   with self.assertRaises(ValueError):Shelf(tmp).handle({'action':'utilityPreferences','values':{'statsLeft':'not-a-sensor'}})
   self.assertEqual(Shelf(tmp).handle({'action':'utilityPreferences'})['values']['statsLeft'],'network')
if __name__=='__main__':unittest.main()
