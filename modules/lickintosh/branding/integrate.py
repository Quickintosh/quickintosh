"""Public product identity; upstream identifiers and legal attribution stay intact."""
from pathlib import Path
import re,shutil,sys
root=Path(sys.argv[1]);here=Path(__file__).parent
assets=root/'assets/branding';assets.mkdir(parents=True,exist_ok=True)
shutil.copyfile(here/'assets/quickintosh.png',assets/'quickintosh.png')
p=root/'ui/topbar/menubar/applemenu/AboutWindow.qml';s=p.read_text()
s=s.replace('readonly property int winHeight: 520','readonly property int winHeight: 420')
a=s.index('                    BoxGlass {');b=s.index('\n                    Row {',a)
s=s[:a]+'''                    Rectangle {
                        anchors.fill:parent;radius:18
                        color:Theme.isLight ? '#f5f5f7':'#242426'
                        border.width:1;border.color:Theme.isLight ? '#22000000':'#28ffffff'
                    }
'''+s[b:]
s=s.replace('text: I18n.tr("About This PC")','text: I18n.tr("About Quickintosh")')
s=s.replace('"/assets/pngs/devices/mbair.png"','"/assets/branding/quickintosh.png"')
s=s.replace('width: 180\n                        height: 110','width: 112\n                        height: 112\n                        sourceSize:Qt.size(224,224)')
s=s.replace('text: _procOS.result !== "" ? _procOS.result : I18n.tr("NixOS")','text: "Quickintosh"')
s=s.replace('color: Qt.rgba(1, 1, 1, 0.80)','color:Theme.textSecondary')
p.chmod(p.stat().st_mode|0o200);p.write_text(s)
p=root/'settingsapp/AboutPage.qml';s=p.read_text().replace("+'/assets/pngs/linux-logo.png'","+'/assets/branding/quickintosh.png'").replace('layer.enabled:!Theme.isLight','layer.enabled:false');p.chmod(p.stat().st_mode|0o200);p.write_text(s)
# Change product-facing text only: never rename imports, DBus interfaces,
# executable names, configuration paths or third-party licence notices.
for folder in ['ui','settingsapp']:
 for p in (root/folder).rglob('*.qml'):
  s=p.read_text();updated=re.sub(r'((?:text|title|description|placeholderText):\s*(?:I18n.tr\()?)([\"\'])([^\n]*?)(\2)',lambda m:m[1]+m[2]+re.sub(r'\b(?:Lickintosh|Liquintosh|QuikShell|QuickShell|MacShell)\b','Quickintosh',m[3])+m[4],s)
  if updated!=s:p.chmod(p.stat().st_mode|0o200);p.write_text(updated)
