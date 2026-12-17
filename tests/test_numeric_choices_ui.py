"""Exercise numeric popup ordering and original model-index activation offscreen."""
from pathlib import Path
import tempfile,subprocess,os,shutil,unittest
ROOT=Path(__file__).resolve().parents[1]
RUNNER=os.environ.get('QUICKINTOSH_TEST_QMLTESTRUNNER') or shutil.which('qmltestrunner')
@unittest.skipUnless(RUNNER,'qmltestrunner is required')
class NumericChoices(unittest.TestCase):
 def test_order_click_and_keyboard(self):
  root=ROOT
  with tempfile.TemporaryDirectory(prefix='qi-numeric-') as directory:
   test=Path(directory)/'components';test.mkdir();(test/'runtime').mkdir(mode=0o700)
   services=test/'qs/services';services.mkdir(parents=True)
   (services/'qmldir').write_text('module qs.services\nsingleton Theme 1.0 Theme.qml\nsingleton AppearanceState 1.0 AppearanceState.qml\nsingleton SettingsPreferences 1.0 SettingsPreferences.qml\nsingleton I18n 1.0 I18n.qml\n')
   (services/'Theme.qml').write_text('pragma Singleton\nimport QtQuick\nQtObject{property bool isLight:false;property color textPrimary:"white";property color textSecondary:"gray";property color fillHover:"#333333"}')
   (services/'AppearanceState.qml').write_text('pragma Singleton\nimport QtQuick\nQtObject{property color wallpaperAccent:"#201061"}')
   gallery=test.parent/'assets/control-gallery';gallery.mkdir(parents=True)
   shutil.copyfile(root/'modules/quickintosh/control-gallery/assets/check.png',gallery/'check.png')
   shutil.copyfile(root/'modules/quickintosh/workspace-overview/assets/expand_more.png',gallery/'expand_more.png')
   (services/'I18n.qml').write_text('pragma Singleton\nimport QtQuick\nQtObject{function tr(value){return String(value)}}')
   (services/'SettingsPreferences.qml').write_text('pragma Singleton\nimport QtQuick\nQtObject{property var accessibility:({reduceMotion:true})}')
   component_root=Path(os.environ.get('QUICKINTOSH_TEST_TAHOE_COMPONENTS',str(root/'modules/quickintosh/experience')))
   for name in ['TahoeCombo.qml','NumericChoiceOrder.js']:shutil.copyfile(component_root/name,test/name)
   shutil.copyfile(ROOT/'tests/fixtures/numeric-choices.qml',test/'tst_numeric.qml')
   env=dict(os.environ,HOME=str(test),XDG_CONFIG_HOME=str(test/'config'),XDG_CACHE_HOME=str(test/'cache'),XDG_STATE_HOME=str(test/'state'),XDG_RUNTIME_DIR=str(test/'runtime'),DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',QT_QPA_PLATFORM='offscreen',QT_QUICK_BACKEND='software')
   env['QML_IMPORT_PATH']=str(test)+':'+env.get('QML_IMPORT_PATH','')
   for key in ['WAYLAND_DISPLAY','DISPLAY','HYPRLAND_INSTANCE_SIGNATURE']:env.pop(key,None)
   result=subprocess.run([RUNNER,'-input',str(test)],env=env,text=True,capture_output=True,timeout=15)
   self.assertEqual(result.returncode,0,result.stdout+result.stderr)
   self.assertNotIn('QWARN',result.stdout+result.stderr)
if __name__=='__main__':unittest.main()
