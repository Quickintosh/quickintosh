"""Inspect the real popup's progressive native height and clipped scroll area."""
import os,sys,json
from pathlib import Path
from PySide6.QtCore import Qt,QTimer
from PySide6.QtWidgets import QApplication
sys.path.insert(0,os.environ['QUICKINTOSH_REVIEW_SOURCE'])
from app import Window,configurePopupEnvironment
from control import ensure
configurePopupEnvironment();QApplication.setAttribute(Qt.AA_ShareOpenGLContexts);app=QApplication(sys.argv);w=Window(ensure(),'text');w.show();r=Path(os.environ['QUICKINTOSH_REVIEW_DIR']);stage=0;cycles=0;heights=[];errors=[]
def finish():
 w.forceClose();app.quit()
def check():
 def got(raw):
  global stage,cycles
  if raw is None:return
  try:
   v=json.loads(raw)
   if not v.get('ready'):return
   cycles+=1
   if stage==0:
    w.runJavaScript("document.getElementById('messages').innerHTML='<p class=message>'+('A complete response with enough content to scroll. '.repeat(100))+'</p>';document.getElementById('text-section').hidden=false;document.getElementById('result').hidden=false")
    stage=1;cycles=0
   elif stage==1:
    heights.append(w.height())
    if cycles<25:return
    assert len(set(heights))>=4,heights
    assert 0<v['client']<v['scroll'],v
    assert v['bar']=='6px' and v['buttons']=='none' and v['clip']=='hidden',v
    w.runJavaScript("document.getElementById('result-scroll').scrollTop=150")
    stage=2;cycles=0
   elif stage==2 and v['top']>0:
    w.grab().save(str(r/'scroll-and-expansion.png'));print('PASS progressive native resize, rounded scroll clipping, thin scrollbar without arrows and working scroll',heights,flush=True);timer.stop();finish()
  except Exception as e:errors.append(str(e));timer.stop();finish()
 w.runJavaScript("(()=>{const p=document.getElementById('result-scroll'),r=document.getElementById('result');return JSON.stringify({ready:!!window.qaChannel&&window.qaChannel.readyState==='open',client:p.clientHeight,scroll:p.scrollHeight,top:p.scrollTop,bar:getComputedStyle(p,'::-webkit-scrollbar').width,buttons:getComputedStyle(p,'::-webkit-scrollbar-button').display,clip:getComputedStyle(r).overflow})})()",got)
timer=QTimer();timer.timeout.connect(check);timer.start(20);QTimer.singleShot(15000,lambda:(errors.append('Motion fixture timed out'),app.quit()));app.exec()
if errors:raise AssertionError(errors)
