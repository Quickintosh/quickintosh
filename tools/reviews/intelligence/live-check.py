"""Account owner's opt-in check: real backend, private surface, synthetic mic."""
import os,json,sys
from pathlib import Path
from PySide6.QtCore import Qt,QTimer
from PySide6.QtGui import QGuiApplication
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'modules/quickintosh/intelligence'))
from app import Window,configurePopupEnvironment
QGuiApplication.setAttribute(Qt.AA_ShareOpenGLContexts);configurePopupEnvironment();app=QGuiApplication(sys.argv)
# Read the capability in memory; never print or copy the account credentials.
connection=json.loads(Path(os.environ['QUICKINTOSH_LIVE_DESCRIPTOR']).read_text())
w=Window(connection,'voice');w.dismissIfInactive=lambda:None;w.show()
def status():w.runJavaScript("JSON.stringify({state:document.body.dataset.state,mode:document.body.dataset.mode,error:document.getElementById('errorMessage').textContent,account:!document.getElementById('account').hidden,caption:document.getElementById('caption').textContent})",lambda value:print('LIVE_STATUS',value,flush=True))
for second in [2,5,12,25,45,58]:QTimer.singleShot(second*1000,status)
QTimer.singleShot(60000,lambda:(setattr(w,'allowClose',True),w.close(),app.quit()))
app.exec()
