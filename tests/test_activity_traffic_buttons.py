import os,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'modules/quickintosh/activity-monitor'))
from PySide6 import QtWidgets as W,QtCore as C,QtTest as T,QtGui as G
from controls import TrafficButton
def move_pointer(window,buttons,index):
 # Qt's offscreen cursor routing emits an extra leave at fractional/device
 # scales. Dispatch native enter/leave events directly for those render tests.
 if W.QApplication.platformName()=='offscreen':
  for button in buttons:W.QApplication.sendEvent(button,C.QEvent(C.QEvent.Leave))
  if index is not None:
   button=buttons[index];local=C.QPointF(button.rect().center());globalPos=C.QPointF(button.mapToGlobal(button.rect().center()));W.QApplication.sendEvent(button,G.QEnterEvent(local,local,globalPos))
 else:T.QTest.mouseMove(window,buttons[index].geometry().center() if index is not None else C.QPoint(2,2))
class TrafficHover(unittest.TestCase):
 def test_hover_is_exclusive_and_clears(self):
  app=W.QApplication.instance() or W.QApplication([]);window=W.QWidget();window.resize(180,70);layout=W.QHBoxLayout(window);buttons=[TrafficButton(k) for k in ['close','minimize','maximize']]
  for b in buttons:layout.addWidget(b);self.assertFalse(b.images['-hover'].isNull(),'Missing installed traffic-light assets')
  window.move(0,0);window.resize(180,70);window.show();app.processEvents()
  try:
   for i,button in enumerate(buttons):
    move_pointer(window,buttons,i);app.processEvents();self.assertEqual([b.hovered for b in buttons],[j==i for j in range(3)]);self.assertEqual(button.size(),C.QSize(16,16))
   move_pointer(window,buttons,None);app.processEvents();self.assertFalse(any(b.hovered for b in buttons))
  finally:window.close()
 def test_finder_dark_pngs_restore_and_visual_states(self):
  app=W.QApplication.instance() or W.QApplication([]);window=W.QWidget();layout=W.QHBoxLayout(window);buttons=[TrafficButton(k) for k in ['close','minimize','maximize']]
  for b in buttons:layout.addWidget(b)
  window.move(0,0);window.resize(180,70);window.show();app.processEvents();directory=Path(os.environ['QUICKINTOSH_TRAFFIC_ASSETS']);review=os.environ.get('QUICKINTOSH_TRAFFIC_REVIEW_DIR')
  try:
   for maximized in [False,True]:
    buttons[2].setMaximized(maximized)
    for index,button in enumerate(buttons):
     name='restore' if index==2 and maximized else button.kind
     for suffix in ['', '-hover','-active']:
      expected=G.QPixmap(str(directory/f'titlebutton-{name}{suffix}-dark@2.png'))
      self.assertFalse(expected.isNull());self.assertEqual(button.images[suffix].toImage(),expected.toImage())
    for index,button in enumerate(buttons):
     move_pointer(window,buttons,index);app.processEvents()
     self.assertEqual([b.hovered for b in buttons],[i==index for i in range(3)])
     if review:
      path=Path(review);path.mkdir(parents=True,exist_ok=True);window.grab().save(str(path/f'{maximized}-{index}-hover.png'))
      button.setDown(True);app.processEvents();window.grab().save(str(path/f'{maximized}-{index}-pressed.png'));button.setDown(False)
    self.assertEqual(buttons[2].accessibleName(),'Restore' if maximized else 'Maximize')
  finally:window.close()
if __name__=='__main__':unittest.main()
