"""Explicit ChatGPT sign-in in an independent, off-the-record browser profile.

Never opens or reads an existing browser profile. Passwords/cookies stay in Qt;
only this login's own access token is sent to the private local account store.
"""
import fcntl,json,os,sys,threading
from pathlib import Path
from PySide6.QtCore import QUrl,QTimer,QObject,Signal
from PySide6.QtWidgets import QApplication,QMainWindow,QLabel
from PySide6.QtWebEngineCore import QWebEngineProfile,QWebEnginePage
from PySide6.QtWebEngineWidgets import QWebEngineView
from control import ensure,request,RUNTIME

class Result(QObject):
    finished=Signal(bool)

class Login(QMainWindow):
    def __init__(self,connection,login_url='https://chatgpt.com/'):
        super().__init__();self.connection=connection;self.pending=False;self.closed=False;self.cookies={}
        self.setWindowTitle('ChatGPT · Inteligence');self.resize(940,760)
        self.profile=QWebEngineProfile(self)  # no named profile or persistent storage
        self.profile.setPersistentCookiesPolicy(QWebEngineProfile.NoPersistentCookies)
        self.profile.cookieStore().cookieAdded.connect(self.cookie)
        self.view=QWebEngineView(self);self.view.setPage(QWebEnginePage(self.profile,self.view));self.setCentralWidget(self.view)
        self.result=Result(self);self.result.finished.connect(self.saved)
        self.view.setUrl(QUrl(login_url))
        self.timer=QTimer(self);self.timer.timeout.connect(self.check);self.timer.start(2500)
    def cookie(self,cookie):
        domain=cookie.domain()
        if not any(domain.lstrip('.')==root or domain.lstrip('.').endswith('.'+root) for root in ('chatgpt.com','openai.com')):return
        value={'name':bytes(cookie.name()).decode('utf8','replace'),'value':bytes(cookie.value()).decode('utf8','replace'),'domain':domain,'path':cookie.path() or '/','httpOnly':cookie.isHttpOnly(),'secure':cookie.isSecure(),'sameSite':'Lax','expires':-1 if cookie.isSessionCookie() else cookie.expirationDate().toSecsSinceEpoch()}
        self.cookies[(value['name'],domain,value['path'])]=value
    def check(self):
        if self.pending or (self.view.url().host()!='chatgpt.com' or self.view.url().scheme()!='https'):return
        self.pending=True
        self.view.page().runJavaScript("fetch('/api/auth/session',{credentials:'same-origin'}).then(r=>r.ok?r.json():null).then(v=>{window.__quickintoshSession=v?.accessToken?{accessToken:v.accessToken,expires:v.expires}:null}).catch(()=>{});",lambda _:QTimer.singleShot(300,self.collect))
    def collect(self):
        if self.closed:return
        if (self.view.url().host()!='chatgpt.com' or self.view.url().scheme()!='https'):self.pending=False;return
        self.view.page().runJavaScript('(()=>{const value=window.__quickintoshSession;delete window.__quickintoshSession;return JSON.stringify(value || null)})()',self.receive)
    def receive(self,value):
        try:data=json.loads(value or 'null')
        except (ValueError,TypeError):data=None
        if not isinstance(data,dict) or not data.get('accessToken'):self.pending=False;return
        data['cookies']=list(self.cookies.values());self.timer.stop()
        def store():
            try:ok=request(self.connection,'/api/web-account',data).get('status')=='authenticated'
            except Exception:ok=False
            try:self.result.finished.emit(ok)
            except RuntimeError:pass
        threading.Thread(target=store,daemon=True).start()
    def saved(self,ok):
        if ok:self.close()
        else:self.pending=False;self.timer.start()
    def closeEvent(self,event):
        self.closed=True;self.timer.stop();self.view.setPage(QWebEnginePage(self.view));self.profile.deleteLater();super().closeEvent(event)

if __name__=='__main__':
    RUNTIME.mkdir(mode=0o700,parents=True,exist_ok=True)
    lock=(RUNTIME/'web-login.lock').open('w')
    try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:sys.exit(0)
    app=QApplication(sys.argv);app.setApplicationName('Inteligence');window=Login(ensure());window.show();sys.exit(app.exec())
