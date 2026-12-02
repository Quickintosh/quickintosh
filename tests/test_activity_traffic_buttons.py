import os,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'modules/quickintosh/activity-monitor'))
from PySide6 import QtWidgets as W,QtCore as C,QtTest as T
from controls import TrafficButton
class TrafficHover(unittest.TestCase):
 def test_hover_is_exclusive_and_clears(self):
  app=W.QApplication.instance() or W.QApplication([]);window=W.QWidget();window.resize(180,70);layout=W.QHBoxLayout(window);buttons=[TrafficButton(k) for k in ['close','minimize','maximize']]
  for b in buttons:layout.addWidget(b);self.assertFalse(b.images['-hover'].isNull(),'Missing installed traffic-light assets')
  window.show();app.processEvents()
  try:
   for i,button in enumerate(buttons):
    T.QTest.mouseMove(window,button.geometry().center());app.processEvents();self.assertEqual([b.hovered for b in buttons],[j==i for j in range(3)]);self.assertEqual(button.size(),C.QSize(16,16))
   T.QTest.mouseMove(window,C.QPoint(2,2));app.processEvents();self.assertFalse(any(b.hovered for b in buttons))
  finally:window.close()
if __name__=='__main__':unittest.main()
