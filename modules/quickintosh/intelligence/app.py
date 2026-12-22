"""Fixed Wayland layer popup with a private off-the-record WebRTC view."""
import argparse,json,os,sys,ctypes
from pathlib import Path
from PySide6.QtCore import Qt,QUrl,QObject,Slot,QTimer,QEvent,QMetaObject,Q_ARG,QFileSystemWatcher,QProcess
from PySide6.QtGui import QColor,QGuiApplication
from PySide6.QtQuick import QQuickView
from PySide6.QtNetwork import QNetworkCookie,QLocalServer,QLocalSocket
from PySide6.QtWebEngineCore import QWebEnginePermission
from PySide6.QtWebEngineQuick import QQuickWebEngineProfile,QtWebEngineQuick
from control import ensure,RUNTIME
from stream_gain import StreamGain
from ui_locale import shell_language,language_script
class Bridge(QObject):
    def __init__(self,window):super().__init__(window);self.window=window
    @Slot(str)
    def setMicrophone(self,name):self.window.streamGain.set_microphone(name)
    @Slot(bool,bool)
    def setAudioRouting(self,share,listen):
        window=self.window;process=window.voiceShare;options=(bool(share),bool(listen))
        if options==window.voiceRoutingOptions:return
        window.voiceRoutingOptions=options;window.voiceShareWanted=any(options)
        if process.state()!=QProcess.NotRunning:window.voiceShareStopping=True;process.terminate()
        elif window.voiceShareWanted:window.startVoiceRouting()
    @Slot(int)
    def setVoiceVolume(self,level):self.window.streamGain.set_level(level)
    @Slot()
    def close(self):self.window.finishDismiss()
    @Slot()
    def inputReady(self):
        self.window.inputReady=True
        self.window.refreshLanguage()
        if self.window.queuedMusic:
            track=self.window.queuedMusic;self.window.queuedMusic=None
            self.window.runJavaScript('window.quickintoshMusic?.('+json.dumps(track)+')')
        if self.window.queuedText:
            text=self.window.queuedText;send=self.window.queuedSubmit;self.window.queuedText='';self.window.queuedSubmit=False
            self.window.runJavaScript('window.quickintoshQueuedType?.('+json.dumps(text)+','+json.dumps(send)+')')
    @Slot()
    def hide(self):self.window.hideNow()
    @Slot(str)
    def openLogin(self,url):
        from urllib.parse import urlparse
        import subprocess
        parsed=urlparse(url)
        if parsed.scheme=='https' and parsed.hostname=='auth.openai.com':subprocess.Popen(['xdg-open',url],start_new_session=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    @Slot(str)
    def openLink(self,url):
        from urllib.parse import urlparse
        import subprocess
        parsed=urlparse(url)
        if parsed.scheme in ('https','http') and parsed.hostname:
            subprocess.Popen(['xdg-open',url],start_new_session=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    @Slot()
    def openVerification(self):
        import subprocess
        subprocess.Popen([os.environ.get('QUICKINTOSH_INTELLIGENCE_PYTHON',sys.executable),str(Path(__file__).with_name('verification.py'))],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
    @Slot()
    def openWebLogin(self):
        import subprocess
        subprocess.Popen([os.environ.get('QUICKINTOSH_INTELLIGENCE_PYTHON',sys.executable),str(Path(__file__).with_name('web_login.py'))],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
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
        height=max(52,min(600,height));self.window.resize(350,height)
        if self.window.popup:
            from shiboken6 import getCppPointer
            self.window.popup.quickintosh_popup_resize(getCppPointer(self.window)[0],height)
class Window(QQuickView):
    def voiceShareFinished(self,*_):
        restart=self.voiceShareStopping and self.voiceShareWanted
        self.voiceShareStopping=False
        if restart:self.startVoiceRouting()
    def startVoiceRouting(self):
        share,listen=self.voiceRoutingOptions
        self.voiceShare.setArguments([str(Path(__file__).with_name('voice_share.py')),str(os.getpid())]+([] if share else ['--no-share'])+(['--listen'] if listen else []));self.voiceShare.start()
    def stopVoiceShare(self):
        self.voiceShareWanted=False
        self.voiceShare.terminate()
        if not self.voiceShare.waitForFinished(4000):self.voiceShare.kill()

    def __init__(self,connection,mode):
        super().__init__();self.allowClose=False;self.closing=False;self.callbacks={};self.serial=0;self.loaded=False;self.lastIntent="";self.shownMode=mode;self.pendingReopen=None;self.inputReady=False;self.queuedText='';self.queuedSubmit=False;self.queuedMusic=None
        self.setTitle('Inteligence');self.setFlags(Qt.Tool|Qt.FramelessWindowHint|Qt.NoDropShadowWindowHint);self.setColor(QColor('transparent'))
        self.resize(350,52);self.setMinimumWidth(350);self.setMaximumWidth(350);self.setResizeMode(QQuickView.SizeRootObjectToView)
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
        self.voiceShareWanted=False;self.voiceShareStopping=False;self.voiceRoutingOptions=(False,False)
        self.voiceShare=QProcess(self);self.voiceShare.setProgram(sys.executable);self.voiceShare.setArguments([str(Path(__file__).with_name('voice_share.py')),str(os.getpid())])
        self.voiceShare.finished.connect(self.voiceShareFinished)
        QGuiApplication.instance().aboutToQuit.connect(self.stopVoiceShare)
        self.streamGain=StreamGain(self)
        self.visibilityChanged.connect(lambda _:self.streamGain.set_active(self.isVisible()))
        QGuiApplication.instance().aboutToQuit.connect(self.streamGain.close)
        self.profile=QQuickWebEngineProfile(self);self.profile.setPersistentCookiesPolicy(QQuickWebEngineProfile.NoPersistentCookies)
        self.bridge=Bridge(self);self.page=self
        origin=QUrl('http://127.0.0.1:'+str(connection['port']));self.url=QUrl(origin.toString()+'/?mode='+mode+'&lang='+shell_language())
        for path in os.environ.get('QUICKINTOSH_INTELIGENCE_QML_IMPORTS','').split(os.pathsep):
            if path:self.engine().addImportPath(path)
        self.rootContext().setContextProperty('assistantProfile',self.profile);self.rootContext().setContextProperty('nativeBridge',self.bridge)
        self.setSource(QUrl.fromLocalFile(str(Path(__file__).with_name('Popup.qml'))))
        if self.status()==QQuickView.Error:raise RuntimeError('Unable to load Inteligence surface: '+'; '.join(error.toString() for error in self.errors()))
        cookie=QNetworkCookie(b'quickintosh_access',connection['access'].encode());cookie.setHttpOnly(True);cookie.setPath('/')
        self.profile.cookieStore().cookieAdded.connect(self.loaded_cookie);self.profile.cookieStore().setCookie(cookie,origin)
        self.idleTimer=QTimer(self);self.idleTimer.setSingleShot(True);self.idleTimer.timeout.connect(self.retire)
        self.cleanupTimer=QTimer(self);self.cleanupTimer.setSingleShot(True);self.cleanupTimer.timeout.connect(self.forceRetire)
        self.visibilityChanged.connect(lambda _:self.publishState())
        self.destroyed.connect(lambda:self.publishState(False))
        self.intentWatcher=QFileSystemWatcher(self)
        RUNTIME.mkdir(mode=0o700,parents=True,exist_ok=True)
        self.intentWatcher.addPath(str(RUNTIME))
        self.intentWatcher.directoryChanged.connect(self.readIntent)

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
    def publishState(self,visible=None):
        value={'visible':self.isVisible() if visible is None else visible,'pid':os.getpid()}
        path=RUNTIME/'popup-state.json';temp=path.with_suffix('.tmp-'+str(os.getpid()))
        try:temp.write_text(json.dumps(value));temp.chmod(0o600);temp.replace(path)
        except OSError:pass
    def hideNow(self):
        self.hide();self.closing=True;self.rootObject().setProperty('dismissed',True)
        if not self.cleanupTimer.isActive():self.cleanupTimer.start(4000)
    def dismiss(self):
        if not self.isVisible() and self.closing:return
        self.hideNow()
        self.runJavaScript('window.quickintoshClose?.()')
    def finishDismiss(self):
        self.cleanupTimer.stop()
        if self.isVisible():return  # An old cleanup must never hide a reopen.
        self.closing=False;self.rootObject().setProperty('suspended',True)
        retention=20000
        if os.environ.get('QUICKINTOSH_REVIEW_DIR'):retention=int(os.environ.get('QUICKINTOSH_REVIEW_IDLE_MS','0'))
        self.idleTimer.start(retention)
    def forceRetire(self):
        # A stuck cleanup must not leave a hidden microphone/renderer behind.
        if not self.isVisible():
            self.allowClose=True;self.close();QGuiApplication.exit(0)
    def retire(self):
        self.readIntent()
        if not self.isVisible():
            self.allowClose=True;self.close();QGuiApplication.exit(0)
    def refreshLanguage(self):
        self.runJavaScript(language_script(shell_language()))
    def reopen(self,mode):
        self.refreshLanguage()
        self.idleTimer.stop();self.cleanupTimer.stop();self.closing=False;self.shownMode=mode
        self.rootObject().setProperty('dismissed',False);self.rootObject().setProperty('suspended',False)
        self.show();self.requestActivate()
        self.runJavaScript('window.quickintoshReopen?.('+json.dumps(mode)+')')
    def readIntent(self,*args):
        try:value=json.loads((RUNTIME/'popup-intent.json').read_text())
        except (OSError,ValueError):return
        self.applyIntent(value)
    def applyIntent(self,value):
        identifier=value.get('id')
        if not identifier or identifier==self.lastIntent:return
        self.lastIntent=identifier
        # Quickshell sends warm commands directly without spawning Python.
        # Keep the watched intent synchronized so an older disk command cannot
        # replay when visibility publishes another runtime file.
        try:
            path=RUNTIME/'popup-intent.json'
            current=json.loads(path.read_text()) if path.exists() else {}
            if current.get('id')!=identifier:
                temp=path.with_suffix('.tmp-'+str(os.getpid()));temp.write_text(json.dumps(value));temp.chmod(0o600);temp.replace(path)
        except (OSError,ValueError):pass
        self.refreshLanguage()
        action=value.get('action');mode=value.get('mode','text')
        if action=='draft':
            text=value.get('text')
            if not isinstance(text,str) or not text.strip():return
            self.reopen('text')
            if self.inputReady:self.runJavaScript('window.quickintoshQueuedType?.('+json.dumps(text[:12000])+',false)')
            else:self.queuedText=text[:12000];self.queuedSubmit=False
            return
        if action=='refresh':
            if self.isVisible():self.runJavaScript('window.quickintoshRefresh?.()')
            return
        if action=='music':
            track=value.get('track')
            if not isinstance(track,dict) or not isinstance(track.get('title'),str):return
            if not self.isVisible():self.reopen('voice')
            if self.inputReady:self.runJavaScript('window.quickintoshMusic?.('+json.dumps(track)+')')
            else:self.queuedMusic=track
            return
        if action=='close':self.dismiss()
        elif action=='toggle':
            if self.isVisible():
                # The microphone button can change modes without a native
                # reopen. Let the actual frontend mode decide toggle/switch.
                script='(()=>{if(window.quickintoshToggle){window.quickintoshToggle('+json.dumps(mode)+');return true}return false})()'
                self.runJavaScript(script,lambda handled:None if handled else self.dismiss())
            else:self.reopen(mode)
    def event(self,event):
        if event.type()==QEvent.KeyPress and not getattr(self,'inputReady',False):
            if event.key() in (Qt.Key_Return,Qt.Key_Enter):self.queuedSubmit=True;return True
            if event.key()==Qt.Key_Backspace:self.queuedText=self.queuedText[:-1];return True
            if event.text() and not (event.modifiers() & (Qt.ControlModifier|Qt.AltModifier|Qt.MetaModifier)):
                self.queuedText=(self.queuedText+event.text())[:4096];return True
        if event.type()==QEvent.Close and not getattr(self,'allowClose',False):
            event.ignore();return True
        return super().event(event)
    def forceClose(self):self.allowClose=True;self.close()
def configurePopupEnvironment():
    # Select LayerShellQt for the popup only, never WebEngine's internal windows.
    os.environ.pop('QT_WAYLAND_SHELL_INTEGRATION',None)
    QtWebEngineQuick.initialize()
def main():
    p=argparse.ArgumentParser();p.add_argument('--mode',choices=['voice','text'],default='voice');args=p.parse_args()
    QGuiApplication.setAttribute(Qt.AA_ShareOpenGLContexts);configurePopupEnvironment()
    app=QGuiApplication(sys.argv);app.setDesktopFileName('org.quickintosh.Intelligence');app.setApplicationName('Inteligence');app.setQuitOnLastWindowClosed(False)
    if '--no-sandbox' in os.environ.get('QTWEBENGINE_CHROMIUM_FLAGS',''):raise RuntimeError('Chromium sandbox must remain enabled')
    # Check the cheap local socket before touching the account service.
    from popup_ipc import send_intent
    try:intent=json.loads((RUNTIME/'popup-intent.json').read_text())
    except (OSError,ValueError):intent=None
    if intent and send_intent(intent):return
    if intent and intent.get('action')=='close':return
    connection=ensure();window=Window(connection,args.mode)
    QLocalServer.removeServer(str(RUNTIME/'window.sock'));server=QLocalServer();server.listen(str(RUNTIME/'window.sock'))
    def incoming():
        client=server.nextPendingConnection();buffer=bytearray()
        def consume():
            buffer.extend(bytes(client.readAll()))
            if len(buffer)>4096:client.disconnectFromServer();return
            while b'\n' in buffer:
                line,rest=bytes(buffer).split(b'\n',1);buffer[:]=rest
                try:window.applyIntent(json.loads(line))
                except (ValueError,TypeError):pass
        client.readyRead.connect(consume)
        client.disconnected.connect(client.deleteLater)
        if client.bytesAvailable():consume()
    server.newConnection.connect(incoming)
    app.aboutToQuit.connect(lambda:QLocalServer.removeServer(str(RUNTIME/'window.sock')))
    def exiting():
        window.publishState(False)
        process=RUNTIME/'popup-process.json'
        try:
            if json.loads(process.read_text()).get('pid')==os.getpid():process.unlink()
        except (OSError,ValueError):pass
    app.aboutToQuit.connect(exiting)
    # A close intent may arrive during Qt/WebEngine imports or service startup.
    try:latest=json.loads((RUNTIME/'popup-intent.json').read_text())
    except (OSError,ValueError):latest=None
    if latest and latest.get('action')=='close':return
    if latest and latest.get('action')=='draft' and isinstance(latest.get('text'),str):
        window.queuedText=latest['text'][:12000]
        window.queuedSubmit=False
    if latest and latest.get('action')=='music':window.queuedMusic=latest.get('track')
    if latest:
        window.lastIntent=latest.get('id','')
        window.shownMode=latest.get('mode',args.mode)
        window.url.setQuery('mode='+window.shownMode+'&lang='+shell_language())
    window.show();window.requestActivate();sys.exit(app.exec())
if __name__=='__main__':main()
