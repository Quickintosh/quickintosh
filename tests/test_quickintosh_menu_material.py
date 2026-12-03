"""Verify final menu adapter on an assembled source without touching the session."""
from pathlib import Path
import subprocess,tempfile,unittest,os
ROOT=Path(__file__).resolve().parents[1]
class MenuMaterial(unittest.TestCase):
 def test_no_live_glass_in_opaque_menus(self):
  source=Path(os.environ.get('QI_MENU_SOURCE',str(Path.home()/'.local/state/quickintosh/active-review/qi-quickintosh-source-review')))
  names=['ui/topbar/menubar/globalmenu/PopupMenu.qml','ui/topbar/menubar/applemenu/AppleMenu.qml','ui/topbar/statusarea/notifcenter/NotifContextMenu.qml','island-shelf/ShelfMenu.qml','ui/topbar/statusarea/StatusSubMenuWindow.qml','ui/widgets/WidgetContextMenu.qml','tahoedock/DockStack.qml','ui/topbar/statusarea/controlcenter/ControlCenter.qml','ui/settings/pages/WidgetsPage.qml','ui/topbar/menubar/globalmenu/data/Terminal.qml']
  with tempfile.TemporaryDirectory() as tmp:
   for name in names:
    p=Path(tmp)/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text((source/name).read_text())
   subprocess.run(['python3',str(ROOT/'modules/quickintosh/quickintosh-menu-review/integrate.py'),tmp],check=True)
   cc=(Path(tmp)/'ui/topbar/statusarea/controlcenter/ControlCenter.qml').read_text()
   self.assertIn("text:I18n.tr('Display')",cc)
   self.assertIn("text:I18n.tr('Sound')",cc)
   self.assertNotIn('color: focusWidget.enabled ? "#fff"',cc)
   subprocess.run(['python3',str(ROOT/'modules/quickintosh/quickintosh-menu-review/integrate.py'),tmp],check=True)
   stack=(Path(tmp)/'tahoedock/DockStack.qml').read_text()
   preference_line=next(line for line in stack.splitlines() if 'id:preferences;' in line)
   self.assertEqual(preference_line.count('background:'),1)
   for name in names[:6]:
    text=(Path(tmp)/name).read_text()
    self.assertNotIn('BoxGlass {',text,name)
    self.assertNotIn('LiquidGlassBackdrop{',text,name)
    self.assertNotIn('FrameAnimation{',text,name)
    self.assertIn('#29292e',text,name)
if __name__=='__main__':unittest.main()
