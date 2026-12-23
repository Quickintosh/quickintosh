import shutil,tempfile,time,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class PrivacyPlacement(unittest.TestCase):
 def test_interrupted_slide_and_endpoints(self):
  from PySide6 import QtWidgets as W,QtQml as Q
  app=W.QApplication.instance() or W.QApplication([]);engine=Q.QQmlEngine();folder=tempfile.TemporaryDirectory();self.addCleanup(folder.cleanup)
  # Alone in a folder, the component does not import the rest of the island.
  component=Q.QQmlComponent(engine,shutil.copy(ROOT/'shell/src/island-shelf/PrivacyPlacement.qml',folder.name));obj=component.create();self.assertIsNotNone(obj,str(component.errors()))
  obj.setProperty('insideX',160);obj.setProperty('outsideX',188);self.assertEqual(obj.property('dotX'),160)
  obj.setProperty('active',True)
  def wait(ms):
   end=time.monotonic()+ms/1000
   while time.monotonic()<end:app.processEvents();time.sleep(.005)
  wait(150);middle=obj.property('dotX');self.assertGreater(middle,160);self.assertLess(middle,188)
  obj.setProperty('active',False);self.assertAlmostEqual(obj.property('dotX'),middle,delta=2);wait(400);self.assertAlmostEqual(obj.property('dotX'),160,delta=.1)
  obj.setProperty('active',True);wait(400);self.assertAlmostEqual(obj.property('dotX'),188,delta=.1)
  obj.deleteLater();app.processEvents()
if __name__=='__main__':unittest.main()
