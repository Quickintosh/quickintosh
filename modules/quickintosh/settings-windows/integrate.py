"""Host settings tasks in native transient windows after all page integrations."""
from pathlib import Path
import re, shutil, sys
root=Path(sys.argv[1])
here=Path(__file__).parent
components=root/'components'
for name in ('SettingsTaskDialog.qml','monitor.png','monitor-LICENSE','close-LICENSE'):
    shutil.copyfile(here/name,components/name)
with (components/'qmldir').open('a') as out:
    out.write('\nSettingsTaskDialog SettingsTaskDialog.qml\n')
for page in ['components/HotCornersSettings','ui/settings/pages/AiSettingsPage']+[
    'settingsapp/'+name for name in ('CloudDriveDetails','CloudConnectionSheet','CloudDrivesPage','ActivityPage','SettingsAppPicker','SettingsContent')]:
    p=root/(page+'.qml')
    s,count=re.subn(r'\bDialog(?=\s*\{)', 'SettingsTaskDialog', p.read_text())
    if not count: raise ValueError(page)
    # Keep nested confirmations attached to their immediate parent.
    owner='' if page.endswith(('CloudConnectionSheet','CloudDriveDetails')) else 'owner:root;'
    # Qt's popup positioner can dereference a destroyed item when its
    # centerIn target belongs to the popup's own native window.
    s,moved=re.subn(r'parent:\s*Overlay\.overlay;?\s*anchors\.centerIn:\s*parent;?',owner,s)
    if not moved or re.search(r'parent:\s*Overlay\.overlay',s):
        raise ValueError(f'Unconverted settings dialog in {page}')
    s=s.replace('id:intelligenceDeleteChat;owner:root;', 'id:intelligenceDeleteChat;owner:intelligenceHistoryDetails.host.contentItem;')
    s=s.replace('sourceComponent:CloudConnectionSheet {','sourceComponent:CloudConnectionSheet { owner:root;')
    s=s.replace(' CloudDriveDetails {',' CloudDriveDetails { owner:root;')
    names='editor|picker|details|disconnectDialog|clearDialog|addQueue|confirmation|clearHistory|intelligence(?:ClearHistory|HarnessSetup|McpSetup|HistoryDetails|DeleteChat|TunnelGuide)'
    s=re.sub(r'\b('+names+r')\.open\(\)',r'\1.present()',s)
    if page.endswith('CloudConnectionSheet'):
        s=s.replace('root.open()', 'root.present()')
    if 'Cloud' in page:
        s=s.replace("'#f5f5f7':'#29292e'","'#ffffff':'#2b2b2d'").replace('border.color:Theme.panelRim',"border.color:Theme.isLight ? '#12000000':'#10ffffff'")
    p.write_text(s)
page=root/'ui/settings/pages/ControlCenterPage.qml'
source=page.read_text()
anchor="Image{anchors.fill:parent;source:Quickshell.shellDir+'/assets/icons/settings-png/'"
assert source.count(anchor)==1
page.write_text(source.replace(anchor,'''Image{anchors.fill:parent;visible:entry.modelData.id==='timerWidget';source:Quickshell.shellDir+"/assets/control-gallery/widget-timer.png";mipmap:true}
      Image{anchors.fill:parent;visible:entry.modelData.id!=='timerWidget';source:Quickshell.shellDir+'/assets/icons/settings-png/' '''))
