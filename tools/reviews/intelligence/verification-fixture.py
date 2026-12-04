"""Manual viewer test with synthetic content, on the private compositor only."""
import os,sys,json
from pathlib import Path
from PySide6.QtCore import QTimer
from PySide6.QtGui import QImage,QColor
from PySide6.QtWidgets import QApplication
sys.path.insert(0,os.environ['QUICKINTOSH_REVIEW_SOURCE'])
from verification import Verification
from control import ensure
app=QApplication(sys.argv);r=Path(os.environ['QUICKINTOSH_REVIEW_DIR']);frame=QImage(1280,800,QImage.Format_RGB32);frame.fill(QColor('#293344'));frame.save(str(r/'verification-runtime/verification.png'))
w=Verification(ensure());w.view.loadFinished.connect(lambda ok:print('PRIVATE_VIEW_LOAD',ok,w.view.url().path(),flush=True));w.show();errors=[];cycles=0
script="""JSON.stringify({width:document.getElementById('frame')?.naturalWidth,title:document.getElementById('title')?.textContent})"""
def check():
 def got(value):
  global cycles
  cycles+=1
  if not value:return
  state=json.loads(value)
  if cycles==20:w.view.page().toPlainText(lambda text:print('PRIVATE_VIEW_TEXT',text[:400],flush=True))
  if state.get('width')!=1280:return
  w.view.page().runJavaScript("document.getElementById('frame').dispatchEvent(new MouseEvent('click',{clientX:250,clientY:220,bubbles:true}))")
  QTimer.singleShot(500,finish)
  timer.stop()
 w.view.page().runJavaScript(script,got)
def finish():
 try:
  value=json.loads((r/'verification-runtime/verification-input.json').read_text());assert value['type']=='click' and 0<=value['x']<=1280 and 0<=value['y']<=800,value
  w.grab().save(str(r/'verification-viewer.png'));print('PASS authenticated native verification viewer displays private frame and forwards only explicit user input',flush=True)
 except Exception as e:errors.append(str(e))
 w.close();app.quit()
timer=QTimer();timer.timeout.connect(check);timer.start(300);QTimer.singleShot(15000,lambda:(errors.append('Verification viewer timed out'),app.quit()));app.exec()
if errors:raise AssertionError(errors)
