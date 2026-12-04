import os,sys,json
from pathlib import Path
from PySide6.QtCore import Qt,QTimer
from PySide6.QtWidgets import QApplication
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'modules/quickintosh/intelligence'))
from app import Window
from control import ensure
QApplication.setAttribute(Qt.AA_ShareOpenGLContexts)
app=QApplication(sys.argv);app.setDesktopFileName('org.quickintosh.Intelligence');window=Window(ensure(),'text');window.show()
root=Path(os.environ['QUICKINTOSH_REVIEW_DIR']);here=Path(__file__).parent;failures=[];checks=set()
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
 js("document.getElementById('input').value='Help me organize my workspace';document.getElementById('composer').requestSubmit()")
def result():
 window.grab().save(str(root/'assistant-response.png'))
 js("document.getElementById('messages').textContent",lambda value:print('UI_RESPONSE',value,flush=True))
 js((here/'local-peer.js').read_text())
 js("document.getElementById('clear').click();window.quickintoshMode('voice')")
def voice():
 window.grab().save(str(root/'assistant-voice.png'))
 js("JSON.stringify({state:document.body.dataset.state,mode:document.body.dataset.mode,error:!document.getElementById('error').hidden,peer:window.qaPeer?.connectionState})",lambda value:check('VOICE_STATE',value,lambda d:d['state']=='listening' and d['peer']=='connected' and not d['error']))
 js("window.quickintoshMode('text')")
def limit():
 js("const oldFetch=window.fetch;window.fetch=async(input,init)=>String(input)==='/api/responses' ? Response.json({error:'usage_limit_reached'},{status:429}):oldFetch(input,init);document.getElementById('input').value='Hello';document.getElementById('composer').requestSubmit()")
def limit_shot():
 window.grab().save(str(root/'assistant-limit.png'))
 js("JSON.stringify({limit:document.getElementById('errorMessage').textContent,retry:!document.getElementById('retry').hidden,microphones:window.qaTracks?.map(t=>t.readyState)})",lambda value:check('LIMIT_AND_MEDIA',value,lambda d:bool(d['limit']) and not d['retry'] and d['microphones'] and all(t=='ended' for t in d['microphones'])))
def close():window.allowClose=True;window.close();app.quit()
QTimer.singleShot(2500,shot);QTimer.singleShot(4000,result);QTimer.singleShot(8000,voice);QTimer.singleShot(9000,limit);QTimer.singleShot(11500,limit_shot);QTimer.singleShot(14000,close)
app.exec()
if checks!={"UI_GEOMETRY","VOICE_STATE","LIMIT_AND_MEDIA"}:failures.append("missing callbacks")
if failures:raise SystemExit("UI checks failed: "+", ".join(failures))
