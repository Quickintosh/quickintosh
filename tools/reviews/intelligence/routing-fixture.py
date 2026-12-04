"""Real native frontend and fake WebRTC, wholly inside the private compositor."""
import os,sys,json
from pathlib import Path
from PySide6.QtCore import Qt,QTimer
from PySide6.QtWidgets import QApplication
sys.path.insert(0,os.environ['QUICKINTOSH_REVIEW_SOURCE'])
from app import Window,configurePopupEnvironment
from control import ensure
configurePopupEnvironment();QApplication.setAttribute(Qt.AA_ShareOpenGLContexts)
app=QApplication(sys.argv);w=Window(ensure(),'voice');w.show();stage=0;cycles=0;errors=[]
def send(text,snapshot=False):
 event={'type':'chat_message_delta','payload':{'delta':{'v':{'message':{'id':'old-snapshot','author':{'role':'user'},'content':{'parts':[text]}}}}}} if snapshot else {'type':'user_transcription_text','payload':{'text':text}}
 w.runJavaScript('window.qaChannel.send('+json.dumps(json.dumps(event))+')')
def check():
 def got(raw):
  global stage,cycles
  try:
   v=json.loads(raw)
   if v.get('peer')!='open':return
   cycles+=1
   if stage==0:
    assert not v['error'] and not v['muted'] and not v['starts'],v
    w.runJavaScript("document.getElementById('input').value='eai blz?';document.getElementById('composer').requestSubmit()")
    stage=1;cycles=0
   elif stage==1 and v['relays']:
    assert not v['starts'] and not v['muted'],v
    send('oi tudo bem?');stage=2;cycles=0
   elif stage==2 and cycles>=5:
    assert not v['starts'],v
    send('apague os arquivos da area de trabalho',True);stage=3;cycles=0
   elif stage==3 and cycles>=5:
    assert not v['starts'],v
    send('veja minha tela');stage=4;cycles=0
   elif stage==4 and v['starts']:
    assert v['starts']==['veja minha tela'],v
    w.runJavaScript("document.getElementById('switch').click()");stage=5;cycles=0
   elif stage==5 and v['stops']:
    w.runJavaScript("document.getElementById('input').value='organize os arquivos na pasta downloads';document.getElementById('composer').requestSubmit()");stage=6;cycles=0
   elif stage==6 and len(v['starts'])==2:
    assert v['starts'][1]=='organize os arquivos na pasta downloads',v
    print('PASS opening and typed/voice greetings stay realtime with tools enabled; historical action cannot execute; direct voice and typed requests start once; Stop returns control',flush=True)
    timer.stop();w.forceClose();QTimer.singleShot(100,app.quit)
  except Exception as e:errors.append(str(e));timer.stop();w.forceClose();app.quit()
 w.runJavaScript("JSON.stringify({peer:window.qaChannel?.readyState,relays:window.qaRelays || [],starts:window.qaStarts || [],stops:window.qaStops || 0,muted:document.getElementById('audio').muted,error:!document.getElementById('error').hidden})",got)
timer=QTimer();timer.timeout.connect(check);timer.start(400)
QTimer.singleShot(22000,lambda:(errors.append('routing timed out at '+str(stage)),app.quit()))
app.exec()
if errors:raise AssertionError(errors)
