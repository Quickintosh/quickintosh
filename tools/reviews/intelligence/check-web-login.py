"""Offline validation of the actual independent Qt login window (no web login)."""
import os,sys
from pathlib import Path
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication
from PySide6.QtWebEngineCore import QWebEngineProfile
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'modules/quickintosh/intelligence'))
import web_login
app=QApplication([]);saved=[]
def store(connection,path,value):
    assert path=='/api/web-account';assert value['accessToken']=='FAKE-OWN-LOGIN-TOKEN-ONLY-FOR-OFFLINE-TEST'
    saved.append(True);return {'status':'authenticated'}
web_login.request=store
window=web_login.Login({'port':1,'access':'TEST-ONLY'},login_url='about:blank')
assert window.profile.isOffTheRecord()
assert window.profile.persistentCookiesPolicy()==QWebEngineProfile.NoPersistentCookies
assert not window.profile.storageName()
window.receive('{"accessToken":"FAKE-OWN-LOGIN-TOKEN-ONLY-FOR-OFFLINE-TEST","expires":"2026-12-05T12:00:00Z"}')
QTimer.singleShot(400,app.quit);app.exec()
assert saved and window.closed
print('PASS independent off-record profile, cookie policy, local credential handoff and automatic login close')
