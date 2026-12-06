"""Break reminders with synthetic time; no desktop, account or notification access."""
from datetime import datetime,timedelta
import importlib.util
from pathlib import Path
import tempfile
import unittest

spec=importlib.util.spec_from_file_location('breather',Path(__file__).parents[1]/'modules/quickintosh/island-shelf/breather.py')
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
class BreaksTest(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
  self.b=mod.Breather(self.temp.name);self.now=datetime(2026,12,6,12).timestamp();self.p={'breaksEnabled':True,'eyesMinutes':5,'stretchMinutes':5,'waterMinutes':5}
 def tick(self,seconds=15,**event):
  self.now+=seconds;return self.b.handle(event,self.p,self.now)
 def due(self):
  self.tick(0)
  for _ in range(21):self.tick()
 def test_due_eye_countdown_cannot_be_acknowledged_early(self):
  self.due();self.assertEqual(self.b.pending,'eyes')
  self.assertEqual(self.tick(0,operation='done',kind='eyes')['counts']['eyes'],0)
  self.assertEqual(self.tick(20,operation='done',kind='eyes')['counts']['eyes'],1)
 def test_capture_defers_for_two_minutes_without_countdown(self):
  self.due();self.tick(0,capturing=True);self.assertEqual(self.b.pending,'')
  for _ in range(7):self.assertTrue(self.tick()['blocked'])
  self.assertFalse(self.tick()['blocked']);self.assertEqual(self.b.pending,'eyes')
 def test_lock_sleep_and_disabled_do_not_advance(self):
  self.tick(0);self.tick(15,locked=True);self.tick(15,locked=True);self.tick(3600)
  self.assertEqual(self.b.remaining['eyes'],300)
  self.p['breaksEnabled']=False
  self.assertTrue(self.tick()['blocked']);self.assertEqual(self.b.remaining['eyes'],300)
 def test_idle_credits_eyes_and_stretch_once_never_water(self):
  self.tick(0,idle=True)
  for _ in range(20):self.tick(idle=True)
  self.assertEqual(self.b.history[self.b.day],{'eyes':1,'stretch':1,'water':0})
 def test_pause_survives_restart_and_resume(self):
  self.tick(0,operation='pause');self.b=mod.Breather(self.temp.name)
  self.assertTrue(self.tick()['blocked']);self.tick(0,operation='resume')
  self.assertFalse(self.tick()['blocked']);self.assertEqual(self.b.path.stat().st_mode & 0o777,0o600)
 def test_acknowledgements_persist_and_reset_at_midnight(self):
  self.tick(0,operation='done',kind='water');self.b=mod.Breather(self.temp.name)
  self.assertEqual(self.tick()['counts']['water'],1)
  self.assertEqual(self.tick(86400)['counts']['water'],0)
 def test_streak_requires_each_half_goal_and_one_grace_per_week(self):
  self.tick(0)
  day=datetime.fromtimestamp(self.now).date()
  for days in (1,3,4):self.b.history[(day-timedelta(days=days)).isoformat()]={'eyes':3,'stretch':2,'water':3}
  self.assertEqual(self.tick()['streak'],3)
  self.b.history[(day-timedelta(days=5)).isoformat()]={'eyes':3,'stretch':2,'water':0}
  self.assertEqual(self.tick()['streak'],3)
 def test_later_rearms_only_current_kind(self):
  self.due();self.tick(0,operation='later');self.assertEqual(self.b.remaining['eyes'],300)
  self.assertEqual(self.b.pending,'stretch')
 def test_manual_break_respects_call_block_and_twenty_second_rest(self):
  self.tick(0,capturing=True)
  self.assertEqual(self.tick(0,operation='start',kind='eyes')['pending'],'')
  for _ in range(8):self.tick()
  self.assertEqual(self.tick(0,operation='start',kind='eyes')['eyeSeconds'],20)
  self.assertEqual(self.tick(20,operation='done',kind='eyes')['counts']['eyes'],1)
 def test_invalid_history_is_ignored_and_week_is_numerical(self):
  import json
  self.b.path.write_text(json.dumps({'history':{'bad':{},'2026-12-06':{'eyes':'not-a-count'}}}))
  self.b=mod.Breather(self.temp.name);report=self.tick(0)
  self.assertEqual(len(report['week']),7)
  self.assertTrue(all(0<=day['progress']<=1 for day in report['week']))
 def test_suspend_cancels_unfinished_eye_countdown(self):
  self.tick(0,operation='start',kind='eyes')
  self.assertEqual(self.tick(3600,operation='done',kind='eyes')['counts']['eyes'],0)
 def test_monday_summary_is_previous_calendar_week(self):
  self.now=datetime(2026,12,7,12).timestamp()
  self.b.history={'2026-12-06':{'eyes':3,'stretch':2,'water':4},'2026-11-29':{'eyes':20,'stretch':20,'water':20}}
  self.assertEqual(self.tick(0)['lastWeek'],{'eyes':3,'stretch':2,'water':4})
if __name__=='__main__':unittest.main()
