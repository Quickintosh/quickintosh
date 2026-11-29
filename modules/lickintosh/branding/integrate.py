"""Public product identity; upstream identifiers and legal attribution stay intact."""
from pathlib import Path
import re,shutil,sys
root=Path(sys.argv[1]);here=Path(__file__).parent
assets=root/'assets/branding';assets.mkdir(parents=True,exist_ok=True)
shutil.copyfile(here/'assets/quickintosh.png',assets/'quickintosh.png')
p=root/'components/AboutCard.qml';shutil.copyfile(here/'AboutCard.qml',p)
p=root/'components/qmldir';text=p.read_text();p.chmod(p.stat().st_mode|0o200);p.write_text(text+'\nAboutCard AboutCard.qml\n' if 'AboutCard AboutCard.qml' not in text else text)
p=root/'ui/topbar/menubar/applemenu/AboutWindow.qml';s=p.read_text()
s=s.replace('readonly property int winHeight: 520','readonly property int winHeight: 420')
a=s.index('                Item {\n                    id: win');b=s.index('                Process {',a)
s=s[:a]+'''                AboutCard {
                    anchors.centerIn:parent;width:root.winWidth;height:root.winHeight
                    logo:Quickshell.shellDir+'/assets/branding/quickintosh.png'
                    facts:[{label:qsTr('Processor'),value:_procCPU.result},{label:qsTr('Graphics'),value:_procGPU.result},{label:qsTr('Memory'),value:_procRAM.result},{label:qsTr('Kernel'),value:_procKernel.result}]
                    onCloseRequested:root.closeRequested()
                    onMoreRequested:{SettingsLauncher.open('about');root.closeRequested()}
                }

'''+s[b:]
s=re.sub(r'GlassBackdrop \{ element: "menus"[^\n]*\}','',s)
p.chmod(p.stat().st_mode|0o200);p.write_text(s)
p=root/'settingsapp/AboutPage.qml';s=p.read_text().replace("+'/assets/pngs/linux-logo.png'","+'/assets/branding/quickintosh.png'").replace('layer.enabled:!Theme.isLight','layer.enabled:false');p.chmod(p.stat().st_mode|0o200);p.write_text(s)
# Change product-facing text only: never rename imports, DBus interfaces,
# executable names, configuration paths or third-party licence notices.
for folder in ['ui','settingsapp','island-shelf','components','calculator']:
 for p in (root/folder).rglob('*.qml'):
  s=p.read_text();updated=re.sub(r'((?:text|title|description|placeholderText):\s*(?:I18n.tr\()?)([\"\'])([^\n]*?)(\2)',lambda m:m[1]+m[2]+re.sub(r'\b(?:Lickintosh|Liquintosh|QuikShell|QuickShell|MacShell)\b','Quickintosh',m[3])+m[4],s)
  if updated!=s:p.chmod(p.stat().st_mode|0o200);p.write_text(updated)

# Generated settings descriptions and translated values are visible product text.
for p in (root/'settingsapp').glob('*.qml'):
 s=p.read_text().replace('Lickintosh','Quickintosh').replace('Liquintosh','Quickintosh')
 p.chmod(p.stat().st_mode|0o200);p.write_text(s)

for folder in ['ui','settingsapp','components']:
 for p in (root/folder).rglob('*.qml'):
  text=p.read_text().replace('About This PC','About Quickintosh')
  if text!=p.read_text():p.chmod(p.stat().st_mode|0o200);p.write_text(text)
p=root/'ui/topbar/menubar/activewindows/ActiveWindow.qml'
if p.exists():
 s=p.read_text().replace('    function formatName(winClass, winTitle) {','    function formatName(winClass, winTitle) {\n        if (/^(org\\.)?quickshell$/i.test(String(winClass || ""))) return "Quickintosh"')
 p.chmod(p.stat().st_mode|0o200);p.write_text(s)
