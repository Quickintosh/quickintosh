import os,sys,json
from pathlib import Path
from PySide6.QtCore import Qt,QTimer
from PySide6.QtWidgets import QApplication
sys.path.insert(0,os.environ.get('QUICKINTOSH_REVIEW_SOURCE',str(Path(__file__).resolve().parents[3]/'modules/quickintosh/intelligence')))
from app import Window,configurePopupEnvironment
from control import ensure
configurePopupEnvironment()
QApplication.setAttribute(Qt.AA_ShareOpenGLContexts)
app=QApplication(sys.argv);app.setDesktopFileName('org.quickintosh.Intelligence');window=Window(ensure(),'text');window.show()
print('POPUP_CONFIG',bool(window.popup),os.environ.get('QUICKINTOSH_INTELIGENCE_POPUP'),flush=True)
root=Path(os.environ['QUICKINTOSH_REVIEW_DIR']);(root/'native-ready').touch();here=Path(__file__).parent;failures=[];checks=set()
def check(name,value,predicate):
 checks.add(name)
 print(name,value,flush=True)
 try:
  if not predicate(json.loads(value)):failures.append(name)
 except (ValueError,TypeError):failures.append(name)

def js(code,callback=None):window.page.runJavaScript(code,callback or (lambda value:None))
def shot():
 window.grab().save(str(root/'assistant-text.png'))
 js("JSON.stringify({selects:document.querySelectorAll('select').length,width:document.getElementById('composer').offsetWidth,height:document.getElementById('composer').offsetHeight,error:!document.getElementById('error').hidden})",lambda value:check('UI_GEOMETRY',value,lambda d:d['selects']==0 and d['width']==344 and d['height']==40 and not d['error']))
def submit():
 js((here/'local-peer.js').read_text())
 js("document.getElementById('input').value='Help me organize my workspace';document.getElementById('composer').requestSubmit()")
def result():
 window.grab().save(str(root/'assistant-response.png'))
 js("JSON.stringify({answer:document.getElementById('messages').textContent,bold:document.querySelector('#messages strong')?.textContent,links:document.querySelectorAll('#messages a').length,tracks:window.qaTracks?.length || 0})",lambda value:check('TEXT_RELAY',value,lambda d:'Your workspace is ready' in d['answer'] and d['tracks']==0 and d['bold']=='workspace' and d['links']==1 and 'turn_private_test' not in d['answer'] and '\ue200' not in d['answer']))
def start_voice():
 js("window.quickintoshMode('voice')")
def voice():
 window.grab().save(str(root/'assistant-voice.png'))
 js("JSON.stringify({conversation:window.qaSessions?.at(-1)?.conversationId,state:document.body.dataset.state,mode:document.body.dataset.mode,error:!document.getElementById('error').hidden,peer:window.qaPeer?.connectionState,label:document.getElementById('state').textContent,inputDisplay:getComputedStyle(document.getElementById('input')).display,voiceDisplay:getComputedStyle(document.getElementById('voiceLabel')).display})",lambda value:check('VOICE_STATE',value,lambda d:d['state']=='listening' and d['peer']=='connected' and d.get('conversation')=='review-conversation' and not d['error'] and d['inputDisplay']=='none' and d['voiceDisplay']!='none' and 'Talk' in d['label']))
def stop_voice():js("window.quickintoshMode('text')")
def limit():
 js("const oldFetch=window.fetch;window.fetch=async(input,init)=>String(input)==='/api/realtime/web' ? Response.json({error:'usage_limit_reached'},{status:429}):oldFetch(input,init);document.getElementById('input').value='Hello';document.getElementById('composer').requestSubmit()")
def limit_shot():
 window.grab().save(str(root/'assistant-limit.png'))
 js("JSON.stringify({limit:document.getElementById('errorMessage').textContent,retry:!document.getElementById('retry').hidden,microphones:window.qaTracks?.map(t=>t.readyState)})",lambda value:check('LIMIT_AND_MEDIA',value,lambda d:bool(d['limit']) and not d['retry'] and d['microphones'] and all(t=='ended' for t in d['microphones'])))
def persistence():
 window.close()
 check('EXPLICIT_CLOSE_ONLY',json.dumps({'visible':window.isVisible()}),lambda d:d['visible'])
def close():window.allowClose=True;window.close();app.quit()
account_only=os.environ.get('QUICKINTOSH_REVIEW_AUTH_REVOKED')=='1'
def account():
 window.grab().save(str(root/'assistant-account.png'))
 js("JSON.stringify({account:!document.getElementById('account').hidden,signin:!document.getElementById('signin').disabled,error:!document.getElementById('error').hidden,description:document.getElementById('signinDescription').textContent})",lambda value:check('UI_ACCOUNT',value,lambda d:d['account'] and d['signin'] and not d['error'] and bool(d['description'])))
if account_only:
 QTimer.singleShot(2500,account);QTimer.singleShot(5000,close)
else:
 QTimer.singleShot(2500,shot);QTimer.singleShot(3200,submit);QTimer.singleShot(7000,result);QTimer.singleShot(8000,start_voice);QTimer.singleShot(12000,voice);QTimer.singleShot(15000,stop_voice);QTimer.singleShot(16000,limit);QTimer.singleShot(19500,limit_shot);QTimer.singleShot(23000,lambda:js("document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape'}))"));QTimer.singleShot(24000,persistence);QTimer.singleShot(26000,close)
app.exec()
expected={'UI_ACCOUNT'} if account_only else {'UI_GEOMETRY','TEXT_RELAY','VOICE_STATE','LIMIT_AND_MEDIA','EXPLICIT_CLOSE_ONLY'}
if checks!=expected:failures.append('missing callbacks')
if failures:raise SystemExit("UI checks failed: "+", ".join(failures))
