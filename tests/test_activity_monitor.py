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

class ThemeSync(unittest.TestCase):
 def test_first_launch_and_accessibility_updates(self):
  import tempfile,json
  from PySide6 import QtWidgets as W
  from theme import Theme
  app=W.QApplication.instance() or W.QApplication([])
  with tempfile.TemporaryDirectory() as home:
   path=Path(home)/'.config/quickintosh/shell-config.json'
   theme=Theme(app,path)
   changes=[]
   theme.changed.connect(lambda:changes.append(theme.preferences))
   def wait_for_change():
    deadline=time.monotonic()+2
    while not changes and time.monotonic()<deadline:app.processEvents();time.sleep(.01)
    self.assertTrue(changes)
   path.parent.mkdir(parents=True)
   path.write_text(json.dumps({'appearance':{'mode':'light','accentOverride':'#9980cd'}}))
   wait_for_change()
   self.assertEqual(theme.state,(False,'#9980cd','#9980cd'))
   changes.clear()
   prefs=path.parent/'core/settings-preferences.json'
   prefs.parent.mkdir()
   prefs.write_text(json.dumps({'accessibility':{'reduceTransparency':True,'reduceMotion':True}}))
   wait_for_change()
   self.assertEqual(changes[-1],(True,True,False))
   theme.deleteLater();app.processEvents()

 def test_live_theme_atomic_replace_invalid_config_and_custom_highlight(self):
  import tempfile,json
  from PySide6 import QtWidgets as W,QtGui as G
  from theme import Theme
  app=W.QApplication.instance() or W.QApplication([])
  with tempfile.TemporaryDirectory() as temp:
   path=Path(temp)/'shell-config.json'
   def write(mode,accent,highlight=None):
    data={'appearance':{'mode':mode,'accentOverride':accent,'highlightMode':'custom' if highlight else 'accent','highlightColor':highlight}}
    tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(data));tmp.replace(path)
   write('light','#aa55ee');theme=Theme(app,path);self.assertFalse(theme.state[0]);self.assertEqual(app.palette().color(G.QPalette.Highlight).name(),'#aa55ee')
   write('dark','#ff8800','#4488ee')
   deadline=time.monotonic()+2
   while not theme.state[0] and time.monotonic()<deadline:app.processEvents();time.sleep(.01)
   self.assertTrue(theme.state[0]);self.assertEqual(app.palette().color(G.QPalette.Highlight).name(),'#4488ee')
   path.write_text('{');theme.reload();self.assertTrue(theme.state[0])
   write('light','#00aa88');theme.reload();self.assertFalse(theme.state[0]);self.assertEqual(app.palette().color(G.QPalette.Highlight).name(),'#00aa88')
   theme.deleteLater();app.processEvents()

class InspectorSafety(unittest.TestCase):
 def test_cancel_keeps_process_alive_and_file_details_are_explicit(self):
  from PySide6 import QtWidgets as W
  from dialogs import ConfirmQuit,OpenFiles
  app=W.QApplication.instance() or W.QApplication([])
  child=subprocess.Popen(['sleep','30'])
  try:
   rows,_=Sampler().sample();row=next(r for r in rows if r['pid']==child.pid)
   dialog=ConfirmQuit(row,None);dialog.show();app.processEvents()
   next(b for b in dialog.findChildren(W.QPushButton) if b.text()=='Cancel').click();self.assertEqual(dialog.result(),0);self.assertIsNone(child.poll())
   task=OpenFiles(row);result=[];task.signals.ready.connect(result.append);task.run();self.assertEqual(len(result),1);self.assertTrue(result[0])
  finally:child.terminate();child.wait(timeout=3)

if __name__=='__main__':unittest.main()
