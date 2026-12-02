import importlib.util,os,subprocess,time,unittest,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'modules/quickintosh/activity-monitor'))
from backend import Sampler
class Metrics(unittest.TestCase):
 def test_real_counters_and_pid_reuse(self):
  sampler=Sampler();sampler.sample();time.sleep(.08);rows,stats=sampler.sample();self.assertTrue(any(r['pid']==os.getpid() for r in rows));self.assertGreater(stats['memory']['total'],0);self.assertTrue(0<=stats['idle']<=100)
  child=subprocess.Popen(['sleep','30'])
  try:
   rows,_=sampler.sample();row=next(r for r in rows if r['pid']==child.pid)
   invalid=dict(row,created=0)
   with self.assertRaises(RuntimeError):sampler.terminate(invalid)
   self.assertIsNone(child.poll());sampler.terminate(row);child.wait(timeout=3)
  finally:
   if child.poll() is None:child.kill();child.wait()
 def test_refuse_self(self):
  s=Sampler();rows,_=s.sample();row=next(r for r in rows if r['pid']==os.getpid())
  with self.assertRaises(PermissionError):s.terminate(row)
class UI(unittest.TestCase):
 def test_filter_sort_tabs_and_sampling(self):
  from PySide6 import QtWidgets as W,QtCore as C
  from app import Monitor,TABS
  app=W.QApplication.instance() or W.QApplication([]);window=Monitor();window.show()
  try:
   deadline=time.monotonic()+5
   while not window.model.rows and time.monotonic()<deadline:app.processEvents();time.sleep(.01)
   self.assertGreater(window.model.rowCount(),0)
   for i,tab in enumerate(TABS):window.tabs.setCurrentIndex(i);app.processEvents();self.assertEqual(window.model.tab,tab);self.assertGreater(window.model.columnCount(),0)
   window.search.setText('definitely-no-process-238829');app.processEvents();self.assertEqual(window.model.rowCount(),0)
   window.search.clear();window.tabs.setCurrentIndex(0);window.model.sort(1,C.Qt.DescendingOrder);values=[r['cpu'] for r in window.model.rows];self.assertEqual(values,sorted(values,reverse=True))
  finally:window.close();app.processEvents()
if __name__=='__main__':unittest.main()
