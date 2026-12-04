"""Native popup approval capture and real button interaction, private compositor."""
import os,sys,json,subprocess
from pathlib import Path
from PySide6.QtCore import Qt,QTimer
from PySide6.QtGui import QGuiApplication
sys.path.insert(0,os.environ['QUICKINTOSH_REVIEW_SOURCE'])
from app import Window,configurePopupEnvironment
from control import ensure
QGuiApplication.setAttribute(Qt.AA_ShareOpenGLContexts);configurePopupEnvironment();app=QGuiApplication(sys.argv);w=Window(ensure(),'voice');w.url.setQuery('lang=pt&mode=voice');w.show();root=Path(os.environ['QUICKINTOSH_REVIEW_DIR']);stage=0;failed=[];laststage=-1;lastdata={}
def check():
 def got(raw):
  global stage,laststage,lastdata
  try:data=json.loads(raw)
  except (TypeError,ValueError):return
  lastdata=data
  if stage!=laststage:print('APPROVAL_STAGE',stage,data,flush=True);laststage=stage
  if os.environ.get('QUICKINTOSH_REVIEW_AUTH_STOP')=='1':
   if stage==0 and data['visible'] and data.get('account') and data.get('stop'):
    stage=11;w.runJavaScript("document.getElementById('switch').click()")
   elif stage==11 and data.get('action')=='stop' and not data['visible']:
    if data.get('tracks',0)!=0:raise AssertionError('Signed-out popup must not open a microphone')
    print('PASS Stop remains available without a ChatGPT login',flush=True);stage=12;QTimer.singleShot(100,finish)
   return
  if stage==0 and data['visible'] and data['buttons']==['Permitir uma vez','Recusar','Parar']:
   stage=1
   QTimer.singleShot(500,capture)
  elif stage==1 and data.get('decision') is True and not data['visible']:
   stage=2;w.runJavaScript("window.qaResetApproval();window.quickintoshRefresh()")
  elif stage==2 and data['visible']:
   stage=3;w.runJavaScript("document.querySelectorAll('#task button')[2].click()")
  elif stage==3 and data.get('decision') is False and not data['visible']:
   stage=4;w.runJavaScript("window.qaResetApproval();window.quickintoshRefresh()")
  elif stage==4 and data['visible']:
   stage=5;w.runJavaScript("document.querySelectorAll('#task button')[3].click()")
  elif stage==5 and data.get('action')=='stop' and not data['visible']:
   stage=6;w.runJavaScript("window.qaResetApproval();window.quickintoshRefresh()")
  elif stage==6 and data['visible'] and data.get('peer')=='open' and data.get('spoken'):
   stage=7;voice('Permitir uma vez','voice-allow')
  elif stage==7 and data.get('decision') is True:
   stage=8;w.runJavaScript("window.qaResetApproval();window.quickintoshRefresh()")
  elif stage==8 and data['visible'] and data.get('peer')=='open':
   stage=9;w.runJavaScript("document.getElementById('input').value='Ative o modo controle total';document.getElementById('composer').requestSubmit()")
  elif stage==9 and data.get('access')=='full':
   stage=10;voice('ative o modo aprovação manual','voice-manual')
  elif stage==10 and data.get('access')=='ask':
   stage=11;w.runJavaScript("document.getElementById('switch').click()")
  elif stage==11 and data.get('action')=='stop' and not data['visible']:
   print('PASS native approval: Allow, Decline, Stop, spoken prompt, voice acceptance, typed full-control mode, voice manual mode, microphone-to-stop button',flush=True);stage=12;QTimer.singleShot(100,finish)
 w.runJavaScript("fetch('/api/features').then(r=>r.json()).then(v=>window.qaAccess=v.accessMode)")
 w.runJavaScript("JSON.stringify({tracks:window.qaTracks?.length || 0,account:!document.getElementById('account').hidden,stop:document.getElementById('switch').classList.contains('is-stop'),access:window.qaAccess,peer:window.qaChannel?.readyState,spoken:window.qaRelays?.some(t=>t.includes('Permissão necessária')),visible:document.getElementById('task')&&!document.getElementById('task').hidden,buttons:[...document.querySelectorAll('#task button')].filter(b=>!b.hidden).map(b=>b.textContent),decision:window.qaApproval,action:window.qaApprovalAction})",got)
def voice(text,identifier):
 event={'type':'chat_message_delta','payload':{'delta':{'v':{'message':{'id':identifier,'author':{'role':'user'},'content':{'parts':[text]}}}}}}
 w.runJavaScript('window.qaChannel.send('+json.dumps(json.dumps(event))+')')
def capture():
 layers=json.loads(subprocess.check_output(['hyprctl','-j','layers'],text=True));entry=next(l for m in layers.values() for g in m['levels'].values() for l in g if l.get('namespace')=='quickintosh-inteligence')
 geometry=f"{entry['x']-14},{entry['y']-14} {entry['w']+28}x{entry['h']+28}"
 subprocess.run(['grim','-g',geometry,str(root/'approval-popup.png')],check=True)
 subprocess.run(['grim',str(root/'approval-desktop.png')],check=True)
 w.runJavaScript("document.querySelector('#task .task-allow').click()")

def finish():w.allowClose=True;w.close();app.quit()
timer=QTimer();timer.setInterval(200);timer.timeout.connect(check);timer.start();QTimer.singleShot(30000,finish);app.exec()
if stage!=12:raise SystemExit('Approval UI did not finish at '+str(stage)+': '+json.dumps(lastdata))
