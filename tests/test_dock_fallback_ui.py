"""Verify actual compiled dock image delegates for empty and broken sources."""
from pathlib import Path
import os,shutil,subprocess,tempfile,unittest
RUNNER=os.environ.get('QUICKINTOSH_TEST_QMLTESTRUNNER') or shutil.which('qmltestrunner')
SOURCE=os.environ.get('QUICKINTOSH_TEST_SHELL_SOURCE')
@unittest.skipUnless(RUNNER and SOURCE,'Built shell and qmltestrunner required')
class DockFallback(unittest.TestCase):
 def test_empty_and_failed_icons_are_visible(self):
  source=Path(SOURCE);text=(source/'tahoedock/DockStack.qml').read_text();a=text.index('  Image{',text.index('  id:entry'));b=text.index('\n  Text{',a);image=text[a:b]
  with tempfile.TemporaryDirectory(prefix='qi-file-fallback-') as directory:
   root=Path(directory);(root/'runtime').mkdir(mode=0o700)
   for name in ['fallback-file.png','fallback-folder.png']:shutil.copyfile(source/'tahoedock'/name,root/name)
   (root/'tst_fallback.qml').write_text('''import QtQuick
import QtTest
Item{width:100;height:100
 QtObject{id:entry;property string source:'';property var item:({directory:false});property bool square:true;property bool fan:false;property int itemIndex:0}
'''+image+'''
 TestCase{name:'DockFallback';when:windowShown
 function init(){entry.item=({directory:false});entry.source=''}
 function test_empty_source(){tryCompare(icon,'status',Image.Ready);verify(String(icon.source).endsWith('fallback-file.png'));verify(icon.paintedWidth>0)}
 function test_missing_source(){ignoreWarning(/.*Cannot open:.*/);entry.source='file:///tmp/quickintosh-nonexistent-test-icon.png';tryCompare(icon,'failed',true);tryCompare(icon,'status',Image.Ready);verify(String(icon.source).endsWith('fallback-file.png'))}
 function test_folder(){entry.item=({directory:true});tryCompare(icon,'status',Image.Ready);verify(String(icon.source).endsWith('fallback-folder.png'))}
 }
}''')
   env=dict(os.environ,HOME=directory,XDG_RUNTIME_DIR=str(root/'runtime'),DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',QT_QPA_PLATFORM='offscreen',QT_QUICK_BACKEND='software')
   for key in ['DISPLAY','WAYLAND_DISPLAY','HYPRLAND_INSTANCE_SIGNATURE']:env.pop(key,None)
   result=subprocess.run([RUNNER,'-input',directory],env=env,text=True,capture_output=True,timeout=15)
   self.assertEqual(result.returncode,0,result.stdout+result.stderr)
if __name__=='__main__':unittest.main()
