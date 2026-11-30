"""Public product identity; upstream identifiers and legal attribution stay intact."""
from pathlib import Path
import re,shutil,sys
root=Path(sys.argv[1]);here=Path(__file__).parent
import subprocess
subprocess.run([sys.executable,str(here/'install_about.py'),str(root)],check=True)
p=root/'settingsapp/AboutPage.qml';s=p.read_text().replace("+'/assets/pngs/linux-logo.png'","+'/assets/branding/quickintosh.png'").replace('layer.enabled:!Theme.isLight','layer.enabled:false');p.chmod(p.stat().st_mode|0o200);p.write_text(s)
# Change product-facing text only: never rename imports, DBus interfaces,
# executable names, configuration paths or third-party licence notices.
for folder in ['ui','settingsapp','island-shelf','components','calculator']:
 for p in (root/folder).rglob('*.qml'):
  s=p.read_text();updated=re.sub(r'((?:text|title|description|placeholderText):\s*(?:I18n.tr\()?)([\"\'])([^\n]*?)(\2)',lambda m:m[1]+m[2]+re.sub(r'\b(?:Quickintosh|Liquintosh|QuikShell|QuickShell|Quickintosh)\b','Quickintosh',m[3])+m[4],s)
  if updated!=s:p.chmod(p.stat().st_mode|0o200);p.write_text(updated)

# Generated settings descriptions and translated values are visible product text.
for p in (root/'settingsapp').glob('*.qml'):
 s=p.read_text().replace('Quickintosh','Quickintosh').replace('Liquintosh','Quickintosh')
 p.chmod(p.stat().st_mode|0o200);p.write_text(s)

for folder in ['ui','settingsapp','components']:
 for p in (root/folder).rglob('*.qml'):
  text=p.read_text().replace('About This PC','About Quickintosh')
  if text!=p.read_text():p.chmod(p.stat().st_mode|0o200);p.write_text(text)
p=root/'ui/topbar/menubar/activewindows/ActiveWindow.qml'
if p.exists():
 s=p.read_text().replace('    function formatName(winClass, winTitle) {','    function formatName(winClass, winTitle) {\n        if (/^(org\\.)?quickshell$/i.test(String(winClass || ""))) return "Quickintosh"')
 p.chmod(p.stat().st_mode|0o200);p.write_text(s)
