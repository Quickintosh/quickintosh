import os,sys,json
from pathlib import Path
from PySide6.QtCore import Qt,QTimer
from PySide6.QtWidgets import QApplication
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'modules/quickintosh/intelligence'))
from app import Window
from control import ensure
app=QApplication(sys.argv);window=Window(ensure(),'text');window.show()
root=os.environ['QUICKINTOSH_REVIEW_DIR']
def shot():
 window.grab().save(root+'/assistant-text.png')
 window.page.runJavaScript("JSON.stringify({model:document.getElementById('models').value,errors:document.getElementById('error').textContent,signin:!document.getElementById('account').hidden})",lambda value:print('UI_STATE',value,flush=True))
 window.page.runJavaScript("document.getElementById('input').value='Help me organize my workspace';document.getElementById('composer').requestSubmit()")
def result():
 window.grab().save(root+'/assistant-response.png')
 window.page.runJavaScript("document.getElementById('messages').textContent",lambda value:print('UI_RESPONSE',value,flush=True))
 window.page.runJavaScript("window.qaTracks=[];const original=navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);navigator.mediaDevices.getUserMedia=async c=>{const s=await original(c);window.qaTracks.push(...s.getTracks());return s};window.quickintoshMode('voice')")
def voice():
 window.grab().save(root+'/assistant-voice.png')
 window.page.runJavaScript("JSON.stringify({errors:document.getElementById('error').textContent,voice:!document.getElementById('voice').hidden})",lambda value:print('VOICE_STATE',value,flush=True))
 window.page.runJavaScript("window.quickintoshMode('text')")
def close():
 window.page.runJavaScript("JSON.stringify(window.qaTracks?.map(t=>t.readyState))",lambda value:print('MEDIA_CLEANUP',value,flush=True))
 QTimer.singleShot(100,lambda:(setattr(window,'allowClose',True),window.close(),app.quit()))
QTimer.singleShot(3500,shot);QTimer.singleShot(5500,result);QTimer.singleShot(8500,voice);QTimer.singleShot(10000,close)
app.exec()
