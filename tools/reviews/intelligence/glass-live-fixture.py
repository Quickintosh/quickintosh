"""Changing backdrop under a static assistant, all inside the private compositor."""
import os,sys,time,subprocess,json
from pathlib import Path
from PySide6.QtCore import QUrl,QTimer
from PySide6.QtGui import QGuiApplication,QImage
from PySide6.QtQuick import QQuickView
r=Path(os.environ['QUICKINTOSH_REVIEW_DIR']);app=QGuiApplication(sys.argv);env=dict(os.environ)
p=r/'backdrop.qml';p.write_text('import QtQuick\nRectangle{width:1920;height:1080;color: "#d03030"; Timer{interval:1800;running:true;onTriggered:parent.color="#30c050"}}')
back=QQuickView();back.setSource(QUrl.fromLocalFile(str(p)));back.showFullScreen()
sys.path.insert(0,os.environ['QUICKINTOSH_REVIEW_SOURCE']);from app import Window,configurePopupEnvironment;from control import ensure
configurePopupEnvironment();w=Window(ensure(),'text');w.show();failed=[]
def capture(name):subprocess.run(['grim',str(r/name)],env=env,check=True)
def first():
 w.runJavaScript("document.getElementById('messages').innerHTML='<p class=message>Static panel</p>';document.getElementById('text-section').hidden=false;document.getElementById('result').hidden=false")
 QTimer.singleShot(700,lambda:capture('glass-before.png'))
 QTimer.singleShot(2600,finish)
def finish():
 try:
  capture('glass-after.png');a=QImage(str(r/'glass-before.png'));b=QImage(str(r/'glass-after.png'));x=a.width()-100;y=120;ca=a.pixelColor(x,y);cb=b.pixelColor(x,y);assert abs(ca.green()-cb.green())+abs(ca.red()-cb.red())>30,(ca.name(),cb.name());print('PASS static assistant glass follows changed backdrop without focus or window movement',ca.name(),cb.name(),flush=True)
 except Exception as e:failed.append(str(e))
 w.forceClose();back.close();app.quit()
QTimer.singleShot(600,first);QTimer.singleShot(10000,app.quit);app.exec()
if failed:raise AssertionError(failed)
