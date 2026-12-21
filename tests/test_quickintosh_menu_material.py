"""Verify final menu adapter on an assembled source without touching the session."""
from pathlib import Path
import subprocess,tempfile,unittest,os
ROOT=Path(__file__).resolve().parents[1]
class MenuMaterial(unittest.TestCase):
 @unittest.skipUnless(os.environ.get('QI_MENU_SOURCE'), 'Needs an assembled shell')
 def test_shared_material_on_popovers(self):
  source=Path(os.environ['QI_MENU_SOURCE'])
  surfaces={
   'tahoedock': ['DockMenuFrame','FileActions','DockStack','TrashConfirm','DockTooltip'],
   'ui/topbar/menubar': ['globalmenu/PopupMenu','applemenu/AppleMenu'],
   'ui/topbar/statusarea': ['ScreenSharingIndicator','StatusSubMenuWindow',
       'notifcenter/NotifContextMenu','notifcenter/NotifItem','systemtray/TrayContextMenuPanel',
       'spotlight/SearchEditMenu','ai/SlashMenu'],
   'components': ['CalculatorApp','ConnectionMenu','TahoeCombo','EmojiPicker'],
   'island-shelf': ['ActionRing','ShelfPanelMaterial','ShelfMenu','SelectionActions',
       'WorkspaceTooltip','FileTray','StorageShelf','TransformWindow','DashboardToolShelf'],
   'quicklook': ['QuickLookWindow','TrimDialog'],
   'ui': ['osd/BTBatteryPopup','widgets/WidgetContextMenu'],
   'settingsapp': ['SettingsNavigation'],
   'capture': ['CaptureGlass'],
  }
  for folder,names in surfaces.items():
   for name in names:
    path=source/folder/(name+'.qml')
    with self.subTest(path=path):
     self.assertRegex(path.read_text(),r'MenuBarMetrics\.(menuFill|submenuFill|darkPopupFill)')
  stack=(source/'tahoedock/DockStack.qml').read_text()
  self.assertNotIn('PrismSurface{',stack)
  self.assertIn('preferences.close()',stack)
  self.assertIn('MenuBarMetrics.blurMenus',stack)
  self.assertIn('MenuBarMetrics.submenuFill',(source/'services/Theme.qml').read_text())
  self.assertIn('Dock.DockTooltip',(source/'ui/topbar/statusarea/controlcenter/ControlTooltip.qml').read_text())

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
   self.assertEqual(stack.split('id:preferences;',1)[1].split('StackOption{',1)[0].count('background:'),1)
   for name in names[:6]:
    text=(Path(tmp)/name).read_text()
    self.assertNotIn('BoxGlass {',text,name)
    self.assertNotIn('LiquidGlassBackdrop{',text,name)
    self.assertNotIn('FrameAnimation{',text,name)
    if 'MenuBarMetrics.' in text and '#29292e' not in text:
     # In assembled shells the opaque fallback is owned by the shared palette.
     metrics=(source/'services/MenuBarMetrics.qml').read_text()
     self.assertRegex(text,r'color:\s*(?:successor \? "transparent" : )?MenuBarMetrics\.(?:menuFill|submenuFill)')
     self.assertIn('#29292e',metrics)
     self.assertIn('!SettingsPreferences.accessibility.reduceTransparency',metrics)
     if 'MenuBarMetrics.submenuFill' in text:
      self.assertIn('solidMenu: !glassEnabled || SettingsPreferences.accessibility.increaseContrast',metrics)
      self.assertIn('submenuFill: solidMenu ?',metrics)
    else:
     self.assertIn('#29292e',text,name)
if __name__=='__main__':unittest.main()
