"""Check desktop menu visibility and move/copy negotiation using compiled QML."""
from pathlib import Path
import os,subprocess,tempfile,shutil,unittest
SOURCE=os.environ.get('QUICKINTOSH_TEST_SHELL_SOURCE');RUNNER=os.environ.get('QUICKINTOSH_TEST_QMLTESTRUNNER') or shutil.which('qmltestrunner')
def block(text,start):
 begin=text.index('{',start);depth=0
 for i in range(begin,len(text)):
  if text[i]=='{':depth+=1
  elif text[i]=='}':
   depth-=1
   if depth==0:return text[start:i+1]
 raise AssertionError('Unbalanced QML fixture')
@unittest.skipUnless(SOURCE and RUNNER,'Compiled shell and qmltestrunner required')
class DesktopItems(unittest.TestCase):
 def test_visibility_and_move_intent(self):
  source=Path(SOURCE);service=(source/'services/DesktopFiles.qml').read_text()
  functions='\n'.join(block(service,service.index('function '+name+'(')) for name in ['dropOperation','desktopMenu','handle','selectOnly','selectMany','toggleSelected'])
  connection=block(service,service.index('Connections{target:WidgetState;function onShowDesktopIconsChanged'))
  with tempfile.TemporaryDirectory(prefix='qi-desktop-items-') as td:
   root=Path(td);(root/'runtime').mkdir(mode=0o700);services=root/'qs/services';services.mkdir(parents=True)
   (services/'qmldir').write_text('module qs.services\nsingleton WidgetState 1.0 WidgetState.qml\nsingleton I18n 1.0 I18n.qml')
   (services/'WidgetState.qml').write_text('pragma Singleton\nimport QtQuick\nQtObject{property bool showDesktopIcons:true;property bool showHidden:false;property bool snapDesktopIcons:true;property string desktopSort:"name";property var desktop:[]}')
   (services/'I18n.qml').write_text('pragma Singleton\nimport QtQuick\nQtObject{function tr(s){return s}}')
   (root/'DesktopFixture.qml').write_text('''import QtQuick
import qs.services
Item{id:root
 property var selection:[];property string renaming:''
 property var model:[{path:'folder',directory:true},{path:'file.txt'},{path:'shortcut.desktop'}]
 function clearSelection(){selection=[]}
'''+functions+'\n'+connection+'''\nRepeater{id:icons;model:WidgetState.showDesktopIcons ? root.model:null;delegate:Item{}}
 property int iconCount:icons.count
}''')
   (root/'tst_desktop.qml').write_text('''import QtQuick
import QtTest
import qs.services
Item{width:200;height:100
 DesktopFixture{id:desktop}
 TestCase{name:'DesktopItems';when:windowShown
 function drop(supported,modifiers,mode,urls){return {hasUrls:true,urls:urls || ['file:///tmp/fixture'],supportedActions:supported,modifiers:modifiers || 0,formats:mode ? ['application/x-quickintosh-file-action']:[],getDataAsString:function(){return mode},proposedAction:Qt.CopyAction}}
 function test_drop_intent(){
  var both=Qt.CopyAction|Qt.MoveAction
  compare(desktop.dropOperation(drop(both)),'move')
  compare(desktop.dropOperation(drop(both,Qt.ControlModifier)),'copy')
  compare(desktop.dropOperation(drop(both,0,'copy')),'copy')
  compare(desktop.dropOperation(drop(Qt.CopyAction)),'copy')
  compare(desktop.dropOperation(drop(Qt.MoveAction,Qt.ControlModifier)),'')
  compare(desktop.dropOperation(drop(Qt.LinkAction,Qt.AltModifier)),'link')
  compare(desktop.dropOperation(drop(both,0,'move')),'move')
  compare(desktop.dropOperation(drop(0)),'')
  compare(desktop.dropOperation(drop(both,0,'',['https://example.invalid/file'])),'')
  compare(desktop.dropOperation(drop(Qt.MoveAction,0,'',['trash:///fixture'])),'move')
 }
 function test_toggle_menu_and_selection(){
  compare(desktop.iconCount,3)
  verify(!desktop.desktopMenu().some(item=>item.action==='cleanup'))
  compare(desktop.desktopMenu().find(item=>item.action==='desktop-items').label,'Hide Desktop Items')
  desktop.selectOnly('file.txt');desktop.renaming='file.txt';desktop.handle('desktop-items',null)
  compare(WidgetState.showDesktopIcons,false);compare(desktop.iconCount,0);compare(desktop.selection.length,0);compare(desktop.renaming,'')
  desktop.selectMany(['file.txt']);compare(desktop.selection.length,0)
  compare(desktop.desktopMenu().find(item=>item.action==='desktop-items').label,'Show Desktop Items')
  compare(desktop.model.length,3)
  desktop.handle('desktop-items',null);compare(desktop.iconCount,3);compare(WidgetState.showDesktopIcons,true)
 }
 }
}''')
   env=dict(os.environ,HOME=td,XDG_CONFIG_HOME=str(root/'config'),XDG_DATA_HOME=str(root/'data'),XDG_STATE_HOME=str(root/'state'),XDG_CACHE_HOME=str(root/'cache'),XDG_RUNTIME_DIR=str(root/'runtime'),DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',QT_QPA_PLATFORM='offscreen',QT_QUICK_BACKEND='software',QML_IMPORT_PATH=td+':'+str(Path(RUNNER).parent.parent/'lib/qt-6/qml'))
   for key in ['DISPLAY','WAYLAND_DISPLAY','HYPRLAND_INSTANCE_SIGNATURE']:env.pop(key,None)
   result=subprocess.run([RUNNER,'-input',td],env=env,capture_output=True,text=True,timeout=15)
   self.assertEqual(result.returncode,0,result.stdout+result.stderr);self.assertNotIn('QWARN',result.stdout+result.stderr)
  state=(source/'services/WidgetState.qml').read_text();self.assertIn('property alias showDesktopIcons: widgetsAdapter.showDesktopIcons',state);self.assertIn('property bool showDesktopIcons:true',state)
  self.assertRegex((source/'ui/desktop/DesktopIconGrid.qml').read_text(),r'model: WidgetState\.showDesktopIcons && \(.*\) \? DesktopFiles\.model:null')
  self.assertIn('root.snapshotRetained && WidgetState.showDesktopIcons ? DesktopFiles.layout',(source/'components/glass/DesktopSnapshot.qml').read_text())
if __name__=='__main__':unittest.main()
