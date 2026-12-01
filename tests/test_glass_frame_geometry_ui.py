"""Run the actual lock glass geometry through parent transforms and display scales."""
from pathlib import Path
import os,subprocess,tempfile,unittest
SOURCE=os.getenv('QUICKINTOSH_TEST_SHELL_SOURCE');RUNNER=os.getenv('QUICKINTOSH_TEST_QMLTESTRUNNER')
@unittest.skipUnless(SOURCE and RUNNER,'Compiled shell and Qt test runner required')
class GlassGeometry(unittest.TestCase):
 def test_live_frame_mapping_at_all_scales(self):
  directory=(Path(SOURCE)/'ui/lockscreen/mac').as_uri()
  qml='''import QtQuick
import QtTest
import "'''+directory+'''" as Mac
Item{id:frame;width:500;height:350
 Item{id:container;x:100;y:70;scale:1.5;transformOrigin:Item.TopLeft
  Mac.Glass{id:glass;x:5;y:7;width:160;height:42;frame:frame}
 }
 TestCase{name:'GlassFrame';when:windowShown
 function test_transforms(){
  tryCompare(glass,'fp',Qt.point(107.5,80.5))
  container.x=140;container.y=90;container.scale=.75
  tryCompare(glass,'fp',Qt.point(143.75,95.25))
  glass.x=16;glass.y=12
  tryCompare(glass,'fp',Qt.point(152,99))
  container.scale=1;container.x=20;container.y=30
  tryCompare(glass,'fp',Qt.point(36,42))
  container.rotation=90
  tryVerify(()=>Math.abs(glass.fp.x-8)<.01 && Math.abs(glass.fp.y-46)<.01)
 }
 }
}'''
  for scale in ['1','1.25','1.5','2']:
   with self.subTest(scale=scale),tempfile.TemporaryDirectory(prefix='qi-glass-geometry-') as td:
    p=Path(td);(p/'runtime').mkdir(mode=0o700);(p/'tst_geometry.qml').write_text(qml)
    env=dict(os.environ,HOME=td,XDG_RUNTIME_DIR=td+'/runtime',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',QT_QPA_PLATFORM='offscreen',QT_QUICK_BACKEND='software',QT_SCALE_FACTOR=scale,QML_IMPORT_PATH=str(Path(RUNNER).parent.parent/'lib/qt-6/qml'))
    for key in ['DISPLAY','WAYLAND_DISPLAY','HYPRLAND_INSTANCE_SIGNATURE']:env.pop(key,None)
    r=subprocess.run([RUNNER,'-input',td],env=env,capture_output=True,text=True,timeout=20)
    self.assertEqual(r.returncode,0,r.stdout+r.stderr)
    for issue in ['ReferenceError','TypeError','Binding loop']:self.assertNotIn(issue,r.stdout+r.stderr)
if __name__=='__main__':unittest.main()
