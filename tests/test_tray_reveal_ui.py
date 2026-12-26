from pathlib import Path
import tempfile,subprocess,os,sys
import unittest,shutil
SOURCE=os.environ.get('QUICKINTOSH_TEST_SHELL_SOURCE')
RUNNER=os.environ.get('QUICKINTOSH_TEST_QMLTESTRUNNER') or shutil.which('qmltestrunner')
@unittest.skipUnless(SOURCE and RUNNER,'Set QUICKINTOSH_TEST_SHELL_SOURCE and QUICKINTOSH_TEST_QMLTESTRUNNER')
class TrayReveal(unittest.TestCase):
 def test_reveal_and_lock_source(self):
  src=Path(SOURCE)
  with tempfile.TemporaryDirectory(prefix='qi-tray-') as td:
   p=Path(td)
   def put(name,text):
    f=p/name;f.parent.mkdir(parents=True,exist_ok=True);f.write_text(text)
   put('SystemTray.qml',(src/'ui/topbar/statusarea/systemtray/SystemTray.qml').read_text())
   put('SysTrayItem.qml','import QtQuick\nItem {property var item;property var hostWindow;implicitWidth:22;implicitHeight:16}')
   put('Quickshell/qmldir','module Quickshell\nDummy 1.0 Dummy.qml\nScriptModel 1.0 ScriptModel.qml')
   put('Quickshell/ScriptModel.qml','import QtQuick\nListModel{property var values:[];onValuesChanged:{clear();for(const value of values)append({modelData:value})}}')
   put('Quickshell/Dummy.qml','import QtQuick\nQtObject{}')
   put('Quickshell/Services/SystemTray/qmldir','module Quickshell.Services.SystemTray\nsingleton SystemTray 1.0 SystemTray.qml')
   put('Quickshell/Services/SystemTray/SystemTray.qml','pragma Singleton\nimport QtQuick\nQtObject{property var items:({values:[]})}')
   put('qs/components/qmldir','module qs.components\nCFVI 1.0 CFVI.qml')
   put('qs/components/CFVI.qml','import QtQuick\nItem{property string icon;property color color;property int size}')
   put('qs/services/qmldir','module qs.services\nsingleton ShellConfig 1.0 ShellConfig.qml\nsingleton TopBarStyle 1.0 TopBarStyle.qml\nsingleton ShellMotion 1.0 ShellMotion.qml')
   put('qs/services/ShellConfig.qml','pragma Singleton\nimport QtQuick\nQtObject{property QtObject options:QtObject{property QtObject topbar:QtObject{property bool trayOnArrowOnly:false}}}')
   put('qs/services/ShellMotion.qml','pragma Singleton\nimport QtQuick\nQtObject{function duration(ms){return ms}}')
   put('qs/services/TopBarStyle.qml','pragma Singleton\nimport QtQuick\nQtObject{function colorFor(screen,side){return "white"}}')
   put('tst_tray.qml','''import QtQuick
  import QtTest
  import qs.services
  import Quickshell.Services.SystemTray as Service
  TestCase {
   name:"TrayReveal";visible:true;when:windowShown;width:400;height:100
   SystemTray{id:tray;hostWindow:({screen:{}})}
   function test_click_reveal(){
   Service.SystemTray.items=({values:[{},{}]});wait(30)
   compare(tray.visibleItems.length,2);compare(tray.hasOverflow,false)
   ShellConfig.options.topbar.trayOnArrowOnly=true;wait(30)
   compare(tray.visibleItems.length,0);compare(tray.hasOverflow,true);compare(tray.expanded,false)
   var arrow=findChild(tray,"system-tray-chevron");verify(arrow.visible)
   mouseClick(arrow);compare(tray.expanded,true);compare(findChild(tray,"system-tray-direction").rotation,180);wait(250);verify(tray.width>30)
   mouseClick(arrow);compare(tray.expanded,false);compare(findChild(tray,"system-tray-direction").rotation,0)
   ShellConfig.options.topbar.trayOnArrowOnly=false;compare(tray.visibleItems.length,2)
   Service.SystemTray.items=({values:[{},{},{},{}]});compare(tray.hasOverflow,true)
   Service.SystemTray.items=({values:[]});compare(tray.hasOverflow,false)
   ShellConfig.options.topbar.trayOnArrowOnly=true;Service.SystemTray.items=({values:[{}]});compare(tray.hasOverflow,true)
   }
  }''')
   (p/'runtime').mkdir(mode=0o700)
   env=dict(os.environ,HOME=td,XDG_RUNTIME_DIR=str(p/'runtime'),QT_QPA_PLATFORM='offscreen',QT_QUICK_BACKEND='software',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',QML_IMPORT_PATH=td+':'+str(Path(RUNNER).parent.parent/'lib/qt-6/qml'))
   for k in ['DISPLAY','WAYLAND_DISPLAY','HYPRLAND_INSTANCE_SIGNATURE']:env.pop(k,None)
   r=subprocess.run([RUNNER,'-input',td],env=env,capture_output=True,text=True)
   print(r.stdout+r.stderr);assert r.returncode==0
   assert 'QWARN' not in r.stdout+r.stderr
   lock=(src/'ui/lockscreen/LockSurface.qml').read_text();assert lock.count('Text.CurveRendering')==3;assert 'lockRasterScale:2*Math.max(1,' in lock;assert 'width*root.lockRasterScale' in lock
   for name in ['LockSurface.qml','mac/Glass.qml']:
    r=subprocess.run([str(Path(RUNNER).with_name('qmlformat')),'-n',str(src/'ui/lockscreen'/name)],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,text=True);assert r.returncode==0,r.stderr
   print('Lock QML parsed; all three clock glyphs use curve rendering; password mask supersampling present. Source:',src)

if __name__=='__main__':unittest.main()
