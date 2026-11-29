"""Use reviewed PNG artwork for settings navigation and control toggles."""
from pathlib import Path
import json,re,shutil,sys
root=Path(sys.argv[1]);assets=Path(__file__).parent/'assets'
def write(p,s):
 if p.is_symlink():p.unlink()
 elif p.exists():p.chmod(p.stat().st_mode|0o200)
 p.write_text(s)
target=root/'assets/icons/settings-png';shutil.copytree(assets,target,dirs_exist_ok=True)
p=root/'settingsapp/catalog.json';catalog=json.loads(p.read_text())
for entry in catalog:
 stem=entry['id'] if (target/(entry['id']+'.png')).exists() else Path(entry.get('icon','')).stem
 if entry['id'] in ('screenshots','screenshot'):stem='screenshots'
 if entry['id'] in ('effects','windows','windows-effects','window-effects'):stem='effects'
 if (target/(stem+'.png')).exists():entry['icon']='../settings-png/'+stem+'.png'
write(p,json.dumps(catalog,ensure_ascii=False,indent=2))
p=root/'ui/settings/pages/ControlCenterPage.qml';s=p.read_text()
mapping={'calcWidget':'calculator','gameModeWidget':'game'}
s=re.sub(r'(id:\s*"([^"]+)"[^\n]*?icon:\s*)"[^"]*"',lambda m:m[1]+'"settings-png/'+mapping.get(m[2],m[2])+'.png"',s)
s=s.replace('CFVI{anchors.fill:parent;visible:!!entry.modelData.icon;icon:entry.modelData.icon;gray:true}',"Image{anchors.fill:parent;source:Quickshell.shellDir+'/assets/icons/settings-png/'+(Theme.isLight ? 'light-':'')+entry.modelData.icon.split('/').pop();sourceSize:Qt.size(128,128);fillMode:Image.PreserveAspectFit;smooth:true;mipmap:true}")
s=re.sub(r"\s*Text\{[^\n]*visible:!entry.modelData.icon[^\n]*\}",'',s)
if 'import Quickshell\n' not in s:s='import Quickshell\n'+s
write(p,s)
p=root/'settingsapp/AppearanceControls.qml'
if not p.exists():
 matches=list(root.rglob('AppearanceControls.qml'));p=matches[0]
s=p.read_text();s=re.sub(r"Text\{(?:font.family:'SF Pro Text';)?anchors.centerIn:parent;text:'\+';font.pixelSize:20;color:Theme.textPrimary\}","Image{anchors.centerIn:parent;width:14;height:14;source:Quickshell.shellDir+'/assets/icons/settings-png/'+(Theme.isLight ? 'light-add.png':'add.png');sourceSize:Qt.size(128,128);sourceClipRect:Qt.rect(20,21,92,88);fillMode:Image.PreserveAspectFit;smooth:true}",s);s=s.replace("Text{anchors.centerIn:parent;text:'+';font.pixelSize:20;color:Theme.textPrimary}","Image{anchors.centerIn:parent;width:14;height:14;source:Quickshell.shellDir+'/assets/icons/settings-png/'+(Theme.isLight ? 'light-add.png':'add.png');sourceSize:Qt.size(128,128);sourceClipRect:Qt.rect(20,21,92,88);fillMode:Image.PreserveAspectFit;smooth:true;opacity:Theme.isLight ? .65:1}")
write(p,s)
