"""Fixed Wayland layer popup with a private off-the-record WebRTC view."""
import argparse,json,os,sys,ctypes
from pathlib import Path
from PySide6.QtCore import Qt,QUrl,QObject,Slot,QTimer,QEvent,QMetaObject,Q_ARG
from PySide6.QtGui import QColor,QGuiApplication
from PySide6.QtQuick import QQuickView
from PySide6.QtNetwork import QNetworkCookie,QLocalServer,QLocalSocket
from PySide6.QtWebEngineCore import QWebEnginePermission
from PySide6.QtWebEngineQuick import QQuickWebEngineProfile,QtWebEngineQuick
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
    @Slot(QUrl,result=bool)
    def allowNavigation(self,url):
        return url.toString()=='about:blank' or url.host()=='127.0.0.1' and url.port()==self.window.url.port()
    @Slot(QUrl,int,result=bool)
    def allowMicrophone(self,origin,feature):
        return origin.host()=='127.0.0.1' and origin.port()==self.window.url.port() and feature==QWebEnginePermission.PermissionType.MediaAudioCapture.value
    @Slot(str,str)
    def scriptResult(self,identifier,result):
        callback=self.window.callbacks.pop(identifier,None)
        if callback:
            try:callback(json.loads(result))
            except (TypeError,ValueError):callback(None)
    @Slot(int)
    def resize(self,height):
        height=max(46,min(600,height));self.window.resize(350,height)
        if self.window.popup:
            from shiboken6 import getCppPointer
            self.window.popup.quickintosh_popup_resize(getCppPointer(self.window)[0],height)
class Window(QQuickView):
    def __init__(self,connection,mode):
        super().__init__();self.allowClose=False;self.closing=False;self.callbacks={};self.serial=0;self.loaded=False
        self.setTitle('Inteligence');self.setFlags(Qt.Tool|Qt.FramelessWindowHint|Qt.NoDropShadowWindowHint);self.setColor(QColor('transparent'))
        self.resize(350,46);self.setMinimumWidth(350);self.setMaximumWidth(350);self.setResizeMode(QQuickView.SizeRootObjectToView)
        self.popup=None
        library=os.environ.get('QUICKINTOSH_INTELIGENCE_POPUP')
        if library and os.environ.get('QT_QPA_PLATFORM','wayland').startswith('wayland'):
            from shiboken6 import getCppPointer
            self.popup=ctypes.CDLL(library)
            self.popup.quickintosh_popup_attach.argtypes=[ctypes.c_void_p];self.popup.quickintosh_popup_attach.restype=ctypes.c_bool
            self.popup.quickintosh_popup_resize.argtypes=[ctypes.c_void_p,ctypes.c_int];self.popup.quickintosh_popup_resize.restype=None
            if not self.popup.quickintosh_popup_attach(getCppPointer(self)[0]):raise RuntimeError('Unable to create Inteligence popup')
        else:
            screen=QGuiApplication.primaryScreen().availableGeometry();self.setPosition(screen.right()-self.width()-13,screen.top()+43)
        self.profile=QQuickWebEngineProfile(self);self.profile.setPersistentCookiesPolicy(QQuickWebEngineProfile.NoPersistentCookies)
        self.bridge=Bridge(self);self.page=self
        origin=QUrl('http://127.0.0.1:'+str(connection['port']));self.url=QUrl(origin.toString()+'/?mode='+mode+'&lang='+os.environ.get('LANG','en')[:2])
        for path in os.environ.get('QUICKINTOSH_INTELIGENCE_QML_IMPORTS','').split(os.pathsep):
            if path:self.engine().addImportPath(path)
        self.rootContext().setContextProperty('assistantProfile',self.profile);self.rootContext().setContextProperty('nativeBridge',self.bridge)
        self.setSource(QUrl.fromLocalFile(str(Path(__file__).with_name('Popup.qml'))))
        if self.status()==QQuickView.Error:raise RuntimeError('Unable to load Inteligence surface: '+'; '.join(error.toString() for error in self.errors()))
        cookie=QNetworkCookie(b'quickintosh_access',connection['access'].encode());cookie.setHttpOnly(True);cookie.setPath('/')
        self.profile.cookieStore().cookieAdded.connect(self.loaded_cookie);self.profile.cookieStore().setCookie(cookie,origin)
        QTimer.singleShot(100,self.load)
    def load(self):
        if not self.loaded:self.loaded=True;self.rootObject().setProperty('pageUrl',self.url)
    def loaded_cookie(self,cookie):
        if bytes(cookie.name())==b'quickintosh_access':self.load()
    def runJavaScript(self,script,callback=None):
        identifier=''
        if callback:self.serial+=1;identifier=str(self.serial);self.callbacks[identifier]=callback
        QMetaObject.invokeMethod(self.rootObject(),'execute',Qt.DirectConnection,Q_ARG('QVariant',script),Q_ARG('QVariant',identifier))
    def grab(self):return self.grabWindow()
    def event(self,event):
        if event.type()==QEvent.Close and not getattr(self,'allowClose',False):
            event.ignore()
            if not self.closing:
                self.closing=True;self.runJavaScript('window.quickintoshClose?.()')
                QTimer.singleShot(1500,self.forceClose)
            return True
        if event.type() in (QEvent.WindowDeactivate,QEvent.FocusOut) and self.isVisible() and not getattr(self,'closing',False):QTimer.singleShot(100,self.dismissIfInactive)
        return super().event(event)
    def forceClose(self):self.allowClose=True;self.close()
    def dismissIfInactive(self):
        if self.isVisible() and not self.isActive() and not self.closing:self.close()
def configurePopupEnvironment():
    # Select LayerShellQt for the popup only, never WebEngine's internal windows.
    os.environ.pop('QT_WAYLAND_SHELL_INTEGRATION',None)
    QtWebEngineQuick.initialize()
def main():
    p=argparse.ArgumentParser();p.add_argument('--mode',choices=['voice','text'],default='voice');args=p.parse_args()
    QGuiApplication.setAttribute(Qt.AA_ShareOpenGLContexts);configurePopupEnvironment()
    app=QGuiApplication(sys.argv);app.setDesktopFileName('org.quickintosh.Intelligence');app.setApplicationName('Inteligence')
    if '--no-sandbox' in os.environ.get('QTWEBENGINE_CHROMIUM_FLAGS',''):raise RuntimeError('Chromium sandbox must remain enabled')
    connection=ensure()
    socket=QLocalSocket();socket.connectToServer(str(RUNTIME/'window.sock'))
    if socket.waitForConnected(100):socket.write(args.mode.encode());socket.waitForBytesWritten(100);return
    window=Window(connection,args.mode)
    QLocalServer.removeServer(str(RUNTIME/'window.sock'));server=QLocalServer();server.listen(str(RUNTIME/'window.sock'))
    def focus():
        client=server.nextPendingConnection();client.waitForReadyRead(100);mode=bytes(client.readAll()).decode();client.disconnectFromServer();window.show();window.requestActivate();window.runJavaScript('window.quickintoshMode?.('+json.dumps(mode)+')')
    server.newConnection.connect(focus)
    app.aboutToQuit.connect(lambda:QLocalServer.removeServer(str(RUNTIME/'window.sock')))
    window.show();sys.exit(app.exec())
if __name__=='__main__':main()
