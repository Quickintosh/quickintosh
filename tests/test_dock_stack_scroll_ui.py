"""Check the real stack view layout keeps its scrollbar outside file cells."""
from pathlib import Path
import os,shutil,subprocess,tempfile,unittest
RUNNER=os.environ.get('QUICKINTOSH_TEST_QMLTESTRUNNER') or shutil.which('qmltestrunner')
@unittest.skipUnless(RUNNER,'qmltestrunner required')
class StackScroll(unittest.TestCase):
 def test_grid_and_list_gutter(self):
  source=(Path(__file__).resolve().parents[1]/'modules/quickintosh/dock/DockStack.qml').read_text()
  snippets=[]
  for current,next_view in [('gridView','listView'),('listView','fanView')]:
   a=source.index('   Component{\n    id:'+current);b=source.index('   Component{\n    id:'+next_view,a);snippets.append(source[a:b])
  with tempfile.TemporaryDirectory(prefix='qi-stack-scroll-') as directory:
   p=Path(directory);(p/'runtime').mkdir(mode=0o700)
   (p/'FileTile.qml').write_text('import QtQuick\nItem{property var item;property int itemIndex;property bool square}')
   (p/'tst_scroll.qml').write_text('''import QtQuick
import QtQuick.Controls
import QtTest
Item{width:560;height:320
 ScrollBar{id:originalBar;visible:false}
 ListModel{id:fileModel}
 Loader{id:view;anchors.fill:parent;sourceComponent:gridView}
'''+''.join(snippets)+'''
 TestCase{name:'StackScroll';when:windowShown
 function test_spacing(){
  for(var i=0;i<40;i++)fileModel.append({payload:{path:'fixture-'+i}})
  var choices=[gridView,listView]
  for(var mode=0;mode<choices.length;mode++){
   view.sourceComponent=choices[mode];wait(50)
   var frame=view.item;var files=frame.children[0];var bar=findChild(frame,'stack-scrollbar')
   verify(bar!==null);compare(bar.width,originalBar.implicitWidth);verify(files.contentHeight>files.height)
   verify(bar.x-files.width>=8,'Scrollbar must remain outside file cells')
   compare(bar.x+bar.width,frame.width)
   files.contentY=70;wait(20);verify(bar.position>0)
   var available=files.width;files.contentY=0;compare(files.width,available)
  }
 }
 }
}''')
   env=dict(os.environ,HOME=directory,XDG_RUNTIME_DIR=str(p/'runtime'),DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',QT_QPA_PLATFORM='offscreen',QT_QUICK_BACKEND='software',QML_IMPORT_PATH=str(Path(RUNNER).parent.parent/'lib/qt-6/qml'))
   for key in ['DISPLAY','WAYLAND_DISPLAY','HYPRLAND_INSTANCE_SIGNATURE']:env.pop(key,None)
   result=subprocess.run([RUNNER,'-input',directory],env=env,text=True,capture_output=True,timeout=15)
   self.assertEqual(result.returncode,0,result.stdout+result.stderr)
   self.assertNotIn('QWARN',result.stdout+result.stderr)
if __name__=='__main__':unittest.main()
