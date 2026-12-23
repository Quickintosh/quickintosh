"""Human interaction with the owned challenge page; never a CAPTCHA solver."""
import os,sys
from PySide6.QtCore import QUrl
from PySide6.QtNetwork import QNetworkCookie
from PySide6.QtWidgets import QApplication,QMainWindow
from PySide6.QtWebEngineCore import QWebEngineProfile,QWebEnginePage,QWebEngineUrlRequestInterceptor
from PySide6.QtWebEngineWidgets import QWebEngineView
from control import ensure
from ui_locale import shell_language
class PrivateRequests(QWebEngineUrlRequestInterceptor):
 def __init__(self,connection,parent):super().__init__(parent);self.port=connection['port'];self.access=connection['access'].encode()
 def interceptRequest(self,info):
  url=info.requestUrl()
  if url.scheme()=='http' and url.host()=='127.0.0.1' and url.port()==self.port:info.setHttpHeader(b'Authorization',b'Bearer '+self.access)
  else:info.block(True)
class Verification(QMainWindow):
 def __init__(self,connection):
  super().__init__();self.setWindowTitle('ChatGPT · Inteligence');self.resize(1040,730)
  self.view=QWebEngineView(self);self.profile=QWebEngineProfile(self);self.profile.setPersistentCookiesPolicy(QWebEngineProfile.NoPersistentCookies)
  self.requests=PrivateRequests(connection,self.profile);self.profile.setUrlRequestInterceptor(self.requests)
  self.view.setPage(QWebEnginePage(self.profile,self.view));self.setCentralWidget(self.view)
  base=QUrl('http://127.0.0.1:'+str(connection['port']))
  cookie=QNetworkCookie(b'quickintosh_access',connection['access'].encode());cookie.setHttpOnly(True);cookie.setPath('/');self.profile.cookieStore().setCookie(cookie,base)
  self.view.setUrl(base.resolved(QUrl('/verification.html?lang='+shell_language())))
if __name__=='__main__':
 app=QApplication(sys.argv);window=Verification(ensure());window.show();sys.exit(app.exec())
