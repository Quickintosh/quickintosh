"""Check the installed lock glass samples the live composed lock background."""
from pathlib import Path
import os,subprocess,tempfile,unittest
SOURCE=os.getenv('QUICKINTOSH_TEST_SHELL_SOURCE');RUNNER=os.getenv('QUICKINTOSH_TEST_QMLTESTRUNNER')
@unittest.skipUnless(SOURCE and RUNNER,'Compiled shell and Qt test runner required')
class LockBackground(unittest.TestCase):
 def test_live_background_sampling(self):
  source=Path(SOURCE);lock=(source/'ui/lockscreen/LockSurface.qml').read_text();a=lock.index('id: lockBackdrop');b=lock.index('readonly property bool reduceMotion',a);settings=lock[a:b]
  for binding in ['frozenSource: background','captureWindows: false','showDesktopItems: false','showDesktopWidgets: false']:self.assertIn(binding,settings)
  self.assertIn('sceneParent: background',lock)
  backdrop=(source/'components/glass/LiquidGlassBackdrop.qml').read_text();start=backdrop.index('    ShaderEffectSource {\n        id: fb');end=backdrop.index('\n    ShaderEffect {',start)
  block=backdrop[start:end].replace('visible: false','visible: true',1).replace('id: fb','id: fb; x:100;width:80;height:80',1)
  qml='''import QtQuick
import QtTest
Item{id:root;width:200;height:100
 property Item frozenSource:background
 property bool ready:true
 property size screenSize:Qt.size(80,80)
 property real aa:1
 Rectangle{id:background;width:80;height:80;color:'blue'
 Rectangle{id:art;anchors.fill:parent;color:'red';opacity:0}
 }
 '''+block+'''
 TestCase{name:'LockBackgroundSync';when:windowShown
 function test_wallpaper_artwork_return(){
  wait(100);compare(grabImage(fb).pixel(40,40),Qt.rgba(0,0,1,1))
  art.opacity=1;wait(100);compare(grabImage(fb).pixel(40,40),Qt.rgba(1,0,0,1))
  art.color='lime';wait(100);compare(grabImage(fb).pixel(40,40),Qt.rgba(0,1,0,1))
  art.opacity=0;wait(100);compare(grabImage(fb).pixel(40,40),Qt.rgba(0,0,1,1))
 }
 }
}'''
  with tempfile.TemporaryDirectory(prefix='qi-lock-background-') as td:
   p=Path(td);(p/'runtime').mkdir(mode=0o700);(p/'tst_background.qml').write_text(qml)
   env=dict(os.environ,HOME=td,XDG_RUNTIME_DIR=td+'/runtime',QT_QPA_PLATFORM='offscreen',QT_QUICK_BACKEND='software',QML_IMPORT_PATH=str(Path(RUNNER).parent.parent/'lib/qt-6/qml'),DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent')
   for key in ['DISPLAY','WAYLAND_DISPLAY','HYPRLAND_INSTANCE_SIGNATURE']:env.pop(key,None)
   result=subprocess.run([RUNNER,'-input',td],env=env,capture_output=True,text=True,timeout=15)
   self.assertEqual(result.returncode,0,result.stdout+result.stderr)
if __name__=='__main__':unittest.main()
