"""Real native frontend and fake WebRTC, wholly inside the private compositor."""
import os,sys,json,time
from pathlib import Path
from PySide6.QtCore import Qt,QTimer
from PySide6.QtWidgets import QApplication
sys.path.insert(0,os.environ['QUICKINTOSH_REVIEW_SOURCE'])
from app import Window,configurePopupEnvironment
from control import ensure
print("ROUTING: native imports ready",flush=True)
configurePopupEnvironment();QApplication.setAttribute(Qt.AA_ShareOpenGLContexts)
desk=Path.home()/'Desktop';desk.mkdir(exist_ok=True);(desk/'one.txt').touch();(desk/'two.png').touch();(desk/'Folder').mkdir(exist_ok=True)
app=QApplication(sys.argv);print('ROUTING: Qt ready',flush=True);connection=ensure();print('ROUTING: service ready',flush=True);w=Window(connection,'voice');w.show();stage=0;cycles=0;errors=[]
def send(text,snapshot=False,fresh=False):
 event={'type':'chat_message_delta','payload':{'delta':{'v':{'message':{'id':'fresh-speech' if fresh else 'old-snapshot','create_time':time.time() if fresh else time.time()-3600,'author':{'role':'user'},'content':{'parts':[text]}}}}}} if snapshot else {'type':'user_transcription_text','payload':{'text':text}}
 w.runJavaScript('window.qaChannel.send('+json.dumps(json.dumps(event))+')')
def check():
 def got(raw):
  global stage,cycles
  if raw is None:return  # QML/WebEngine has not finished creating the document.
  try:
   v=json.loads(raw)
   if v.get('peer')!='open':return
   cycles+=1
   if stage==0:
    assert not v['error'] and not v['muted'] and not v['starts'] and not v['systemAudioRequests'],v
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
    send('Consegue',True,True);stage=32;cycles=0
   elif stage==32 and cycles>=1:
    event={'type':'chat_message_delta','payload':{'delta':{'v':[{'p':'/message/content/parts/0','o':'append','v':' contar quantos itens tem na minha área de trabalho agora'}]}}}
    w.runJavaScript('window.qaChannel.send('+json.dumps(json.dumps(event))+')');stage=31;cycles=0
   elif stage==31 and v.get('observation'):
    assert not v['starts'] and v['observation']['files']==2 and v['observation']['directories']==1 and v['observation']['total']==3,v
    if not any('2 files' in text or '2 arquivos' in text for text in v['relays']):return
    send('veja minha tela');stage=4;cycles=0
   elif stage==4 and v['starts']:
    assert v['starts']==['veja minha tela'],v
    event={'type':'chat_message_delta','payload':{'delta':{'v':{'message':{'id':'parallel-voice','author':{'role':'assistant'},'content':{'parts':['Missing turn_token — fabricated voice answer']}}}}}}
    w.runJavaScript('window.qaChannel.send('+json.dumps(json.dumps(event))+')');stage=40;cycles=0
   elif stage==40 and cycles>=2:
    assert 'Missing turn_token' not in v['answer'] and v['muted'],v
    send('oi tudo bem?');stage=42;cycles=0
   elif stage==42 and cycles>=4:
    assert len(v['starts'])==1 and not v['muted'],v
    send('Você ainda está trabalhando nisso?');stage=43;cycles=0
   elif stage==43 and v['steers']:
    assert len(v['starts'])==1 and any('User message:' in text for text in v['relays']),v
    w.runJavaScript('window.qaProgress=true');stage=41;cycles=0
   elif stage==41 and any('Confirmed tool result available' in text for text in v['relays']):
    assert len(v['starts'])==1,v
    w.runJavaScript("document.getElementById('switch').click()");stage=5;cycles=0
   elif stage==5 and v['stops']:
    w.runJavaScript("document.getElementById('input').value='organize os arquivos na pasta downloads';document.getElementById('composer').requestSubmit()");stage=6;cycles=0
   elif stage==6 and len(v['starts'])==2:
    assert v['starts'][1]=='organize os arquivos na pasta downloads',v
    w.runJavaScript("window.quickintoshMode('text').then(()=>{document.getElementById('input').value='oi';document.getElementById('composer').requestSubmit()})");stage=7;cycles=0
   elif stage==7 and cycles>=3:
    assert v['sessions']==1 and v['mode']=='text' and not v['error'],v
    w.runJavaScript("window.qaChannel.send(JSON.stringify({type:'live_captioning_text',payload:{text:'Only these words were spoken.'}}))");stage=8;cycles=0
   elif stage==8 and v['spoken']=='Only these words were spoken.':
    assert 'Only these words' not in v['answer'],v
    w.grab().save(str(Path(os.environ['QUICKINTOSH_REVIEW_DIR'])/'separate-captions-and-text.png'))
    w.runJavaScript("window.quickintoshMusic({title:'Fixture Song',artist:'Fixture Artist',url:'https://www.shazam.com/track/1'})");stage=9;cycles=0
   elif stage==9 and 'Fixture Song' in v['answer']:
    assert len(v['starts'])==2,v
    music_messages=[message for message in v['relays'] if 'The user used Music Finder' in message]
    assert music_messages and 'Read this message aloud' not in music_messages[-1],v
    print('PASS music result joins current conversation without starting another executor; opening and typed/voice greetings stay realtime with tools enabled; historical action cannot execute; spoken desktop count matches real private files without an executor; direct voice and typed requests start once; Stop returns control',flush=True)
    timer.stop();w.forceClose();QTimer.singleShot(100,app.quit)
  except Exception as e:errors.append(str(e));timer.stop();w.forceClose();app.quit()
 w.runJavaScript("JSON.stringify({mode:document.body.dataset.mode,sessions:window.qaSessions?.length,spoken:document.getElementById('speech-caption').textContent,peer:window.qaChannel?.readyState,relays:window.qaRelays || [],starts:window.qaStarts || [],stops:window.qaStops || 0,steers:window.qaSteers || [],systemAudioRequests:window.qaSystemAudioRequests || 0,observation:window.qaObservation,muted:document.getElementById('audio').muted,answer:document.getElementById('messages').textContent,error:!document.getElementById('error').hidden})",got)
timer=QTimer();timer.timeout.connect(check);timer.start(400)
QTimer.singleShot(45000,lambda:(errors.append('routing timed out at '+str(stage)),app.quit()))
app.exec()
if errors:raise AssertionError(errors)
