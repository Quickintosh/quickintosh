"""Actual native popup frame latency while production glow reacts to its state."""
import os,sys,json,time
from pathlib import Path
from PySide6.QtCore import Qt,QTimer
from PySide6.QtGui import QGuiApplication
sys.path.insert(0,os.environ['QUICKINTOSH_POPUP_SOURCE'])
from app import Window,configurePopupEnvironment
from control import ensure
QGuiApplication.setAttribute(Qt.AA_ShareOpenGLContexts);configurePopupEnvironment();app=QGuiApplication(sys.argv);app.setQuitOnLastWindowClosed(False)
w=Window(ensure(),'voice');samples=[];awaiting=False;start=0;cycles=0

def open_popup():
 global awaiting,start
 awaiting=True;start=time.monotonic()
 if samples:w.reopen('voice')
 else:w.show()

def frame():
 global awaiting,cycles
 if not awaiting:return
 awaiting=False;samples.append(round((time.monotonic()-start)*1000,3));cycles+=1
 print('POPUP_FRAME',cycles,samples[-1],flush=True)
 # Keep the full 1600 ms effect, then use the real dismissal/reopen path.
 QTimer.singleShot(1800,close_popup)

def close_popup():
 if cycles>=8:
  print('POPUP_TIMINGS',json.dumps(samples),flush=True);w.dismiss();QTimer.singleShot(600,lambda:(w.forceClose(),app.quit()));return
 w.dismiss();QTimer.singleShot(400,open_popup)
w.frameSwapped.connect(frame);QTimer.singleShot(0,open_popup);QTimer.singleShot(28000,app.quit);app.exec()
assert len(samples)==8,samples
