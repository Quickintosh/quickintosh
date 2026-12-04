"""Native movable voice/text assistant, with a private off-the-record WebRTC view."""
import argparse,json,os,sys
from pathlib import Path
from PySide6.QtCore import Qt,QUrl,QObject,Slot,QTimer,QProcess
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QApplication,QMainWindow
from PySide6.QtNetwork import QNetworkCookie,QLocalServer,QLocalSocket
from PySide6.QtWebEngineCore import QWebEngineProfile,QWebEnginePage,QWebEngineSettings
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWebChannel import QWebChannel
from control import ensure,RUNTIME
class Bridge(QObject):
    def __init__(self,window):super().__init__(window);self.window=window
    @Slot()
    def close(self):self.window.allowClose=True;self.window.close()
    @Slot(str)
    def openLogin(self,url):
        from urllib.parse import urlparse
        import subprocess
        parsed=urlparse(url)
        if parsed.scheme=='https' and parsed.hostname=='auth.openai.com':subprocess.Popen(['xdg-open',url],start_new_session=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    @Slot()
    def drag(self):
        if self.window.windowHandle():self.window.windowHandle().startSystemMove()
    @Slot(int)
    def resize(self,height):self.window.setFixedSize(350,max(46,min(600,height)))
class Window(QMainWindow):
    def __init__(self,connection,mode):
        super().__init__();self.allowClose=False;self.closing=False
        self.setWindowTitle('Inteligence');self.setWindowFlags(Qt.Tool|Qt.FramelessWindowHint|Qt.NoDropShadowWindowHint);self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedSize(350,46)
        self.placementAttempts=0
        self.placement=QProcess(self)
        self.placement.finished.connect(self.positioned)
        screen=QApplication.primaryScreen().availableGeometry();full=QApplication.primaryScreen().geometry();self.move(screen.right()-self.width()-13,max(screen.top()+11,full.top()+43))
        self.view=QWebEngineView(self);self.profile=QWebEngineProfile(self)
        self.page=QWebEnginePage(self.profile,self.view);self.page.setBackgroundColor(QColor('transparent'));self.view.setPage(self.page);self.setCentralWidget(self.view)
        self.view.setStyleSheet('background:transparent;border:0')
        self.profile.setPersistentCookiesPolicy(QWebEngineProfile.NoPersistentCookies)
        self.page.settings().setAttribute(QWebEngineSettings.PlaybackRequiresUserGesture,False)
        self.page.settings().setAttribute(QWebEngineSettings.JavascriptCanOpenWindows,False)
        self.channel=QWebChannel(self.page);self.bridge=Bridge(self);self.channel.registerObject('native',self.bridge);self.page.setWebChannel(self.channel)
        self.page.featurePermissionRequested.connect(self.permission)
        origin=QUrl('http://127.0.0.1:'+str(connection['port']))
        cookie=QNetworkCookie(b'quickintosh_access',connection['access'].encode());cookie.setHttpOnly(True);cookie.setPath('/');self.profile.cookieStore().setCookie(cookie,origin)
        self.url=QUrl(origin.toString()+'/?mode='+mode+'&lang='+os.environ.get('LANG','en')[:2])
        # Ensure the HttpOnly capability is installed before the first request.
        self.profile.cookieStore().cookieAdded.connect(self.loaded_cookie)
        QTimer.singleShot(80,lambda:self.view.load(self.url) if not self.view.url().isValid() else None)
        self.page.navigationRequested.connect(self.navigation)
    def showEvent(self,event):
        super().showEvent(event)
        if os.environ.get('HYPRLAND_INSTANCE_SIGNATURE') and self.placementAttempts==0:QTimer.singleShot(25,self.place)
    def place(self):
        if self.placement.state()!=QProcess.NotRunning or not self.isVisible():return
        self.placementAttempts+=1
        code='for _,w in ipairs(hl.get_windows()) do if w.pid=='+str(os.getpid())+' then if not w.floating then hl.dispatch(hl.dsp.window.float({action="enable",window="address:"..w.address})) end;local m=w.monitor;if m then hl.dispatch(hl.dsp.window.move({x=m.x+math.floor(m.width/m.scale)-350-14,y=m.y+43,window="address:"..w.address}));print("inteligence-placed") end end end'
        self.placement.start('hyprctl',['eval',code])
    def positioned(self,*args):
        if b'inteligence-placed' not in bytes(self.placement.readAllStandardOutput()) and self.placementAttempts<6:QTimer.singleShot(50,self.place)
    def loaded_cookie(self,cookie):
        if bytes(cookie.name())==b'quickintosh_access' and not self.view.url().isValid():self.view.load(self.url)
    def permission(self,origin,feature):
        allow=origin.host()=='127.0.0.1' and origin.port()==self.url.port() and feature==QWebEnginePage.MediaAudioCapture
        self.page.setFeaturePermission(origin,feature,QWebEnginePage.PermissionGrantedByUser if allow else QWebEnginePage.PermissionDeniedByUser)
    def navigation(self,request):
        url=request.url()
        if url.host()!='127.0.0.1' or url.port()!=self.url.port():request.reject()
    def closeEvent(self,event):
        if self.allowClose:event.accept();return
        event.ignore()
        if self.closing:return
        self.closing=True;self.page.runJavaScript('window.quickintoshClose?.()')
        QTimer.singleShot(1500,lambda:(setattr(self,'allowClose',True),self.close()))
def main():
    p=argparse.ArgumentParser();p.add_argument('--mode',choices=['voice','text'],default='voice');args=p.parse_args()
    QApplication.setAttribute(Qt.AA_ShareOpenGLContexts)
    app=QApplication(sys.argv);app.setDesktopFileName('org.quickintosh.Intelligence');app.setApplicationName('Inteligence')
    if '--no-sandbox' in os.environ.get('QTWEBENGINE_CHROMIUM_FLAGS',''):raise RuntimeError('Chromium sandbox must remain enabled')
    connection=ensure();window=Window(connection,args.mode)
    # One surface: a second shortcut focuses it rather than capturing twice.
    socket=QLocalSocket();socket.connectToServer(str(RUNTIME/'window.sock'))
    if socket.waitForConnected(100):socket.write(args.mode.encode());socket.waitForBytesWritten(100);return
    QLocalServer.removeServer(str(RUNTIME/'window.sock'));server=QLocalServer();server.listen(str(RUNTIME/'window.sock'))
    def focus():
        client=server.nextPendingConnection();client.waitForReadyRead(100);mode=bytes(client.readAll()).decode();client.disconnectFromServer();window.show();window.raise_();window.activateWindow();window.page.runJavaScript('window.quickintoshMode?.('+json.dumps(mode)+')')
    server.newConnection.connect(focus)
    app.aboutToQuit.connect(lambda:QLocalServer.removeServer(str(RUNTIME/'window.sock')))
    window.show();sys.exit(app.exec())
if __name__=='__main__':main()
