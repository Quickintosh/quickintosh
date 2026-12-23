"""Evaluate actual compiled desktop grid formulas across viewport and icon sizes."""
import os,shutil,subprocess,tempfile,unittest
from pathlib import Path
SOURCE=os.getenv('QUICKINTOSH_TEST_SHELL_SOURCE');RUNNER=os.getenv('QUICKINTOSH_TEST_QMLTESTRUNNER') or shutil.which('qmltestrunner')
@unittest.skipUnless(SOURCE and RUNNER,'Compiled source and Qt test runner required')
class GridSpacing(unittest.TestCase):
 def test_selected_cells_always_have_a_gutter(self):
  text=(Path(SOURCE)/'ui/desktop/DesktopIconGrid.qml').read_text();names=['iconW','iconH','iconPad','iconCols','iconRows','iconStepX','iconStepY']
  declarations=[]
  for name in names:
   line=next(line.strip() for line in text.splitlines() if 'property ' in line and ' '+name+':' in line)
   declarations.append(line.replace('WidgetState.iconSize','stage.iconSize').replace('WidgetState.iconSpacing','stage.iconSpacing'))
  fixture='''import QtQuick
import QtTest
Item{width:400;height:300
 Item{id:stage;width:1920;height:1080;property real iconSize:56;property real iconSpacing:24
 '''+'\n'.join(declarations)+'''
 }
 TestCase{name:'DesktopGridSpacing';when:windowShown
 function test_geometry(){
  for(var w of [640,800,1280,1920,2560])for(var h of [480,720,1080,1440])for(var size of [32,56,64,96,128])for(var gap of [8,24,40]){
   stage.width=w;stage.height=h;stage.iconSize=size;stage.iconSpacing=gap
   verify(stage.iconH>=size+52)
   if(stage.iconCols>1)verify(stage.iconStepX-stage.iconW>=7.99)
   if(stage.iconRows>1)verify(stage.iconStepY-stage.iconH>=7.99)
   verify(stage.iconCols*stage.iconW+(stage.iconCols-1)*8<=w-stage.iconPad*2+.01)
   verify(stage.iconRows*stage.iconH+(stage.iconRows-1)*8<=h-stage.iconPad*2+.01)
  }
 }
 }
}'''
  with tempfile.TemporaryDirectory(prefix='qi-desktop-spacing-') as td:
   p=Path(td);(p/'runtime').mkdir(mode=0o700);(p/'tst_grid.qml').write_text(fixture)
   env=dict(os.environ,HOME=td,XDG_RUNTIME_DIR=td+'/runtime',QT_QPA_PLATFORM='offscreen',QT_QUICK_BACKEND='software',QML_IMPORT_PATH=str(Path(RUNNER).parent.parent/'lib/qt-6/qml'),DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent')
   for key in ['DISPLAY','WAYLAND_DISPLAY','HYPRLAND_INSTANCE_SIGNATURE']:env.pop(key,None)
   result=subprocess.run([RUNNER,'-input',td],env=env,capture_output=True,text=True,timeout=15)
   self.assertEqual(result.returncode,0,result.stdout+result.stderr)
  self.assertIn('anchors.margins: 4\n        radius: 10',(Path(SOURCE)/'ui/desktop/DesktopIcon.qml').read_text())
if __name__=='__main__':unittest.main()
