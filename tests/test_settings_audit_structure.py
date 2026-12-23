"""Island settings keep their actions, and a late reply cannot show an error on another page."""
import unittest
from pathlib import Path
SHELL=Path(__file__).resolve().parents[1]/'shell/src'
class AuditStructure(unittest.TestCase):
 def test_island_keeps_existing_actions_and_groups(self):
  page=(SHELL/'ui/settings/pages/RosaPage.qml').read_text()
  for key in ['commandShowClock','commandShowMedia','idleAutoHide','idleHideSeconds','mediaColorMode','mediaCustomColor','mediaGradientCustom','mediaGradientEnd','mediaGradient','privacy','reserveClockSpace','voiceClassic','voiceDuration','voiceLayout','workspaceIndicators']:
   self.assertIn('Rosa.IslandConfig.setStyle("'+key+'"',page)
  self.assertIn('SettingsPreferences.focus.autoDndSharing',page)
  for section in ['Shape & Material','Navigation & Favorites','Contextual Icons','Calls & Privacy','Advanced']:self.assertIn('I18n.tr("'+section+'")',page)
  self.assertIn('root.advancedOptions ? Rosa.IslandConfig.groups:[]',page)
  self.assertIn('["auto","focus","minimized"]',page)
 def test_late_query_error_is_scoped_to_page(self):
  state=(SHELL/'services/SettingsState.qml').read_text()
  self.assertIn('epoch:pageEpoch',state);self.assertIn("request.kind==='action' || request.epoch===root.pageEpoch",state)
  self.assertIn('root.failed(request?.name || event.name || \'\',event.message)',state)
 def test_paths_keep_action_and_dialog(self):
  row=(SHELL/'settingsapp/SettingsPathRow.qml').read_text()
  self.assertIn('root.edited(',row);self.assertIn('FolderDialog',row);self.assertNotIn('Layout.maximumWidth:root.width*.47',row)
if __name__=='__main__':unittest.main()
