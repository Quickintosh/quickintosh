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
bounds=json.loads((Path(__file__).parent/'symbol-bounds.json').read_text())
s=s.replace('id:root','id:root\n readonly property var symbolBounds:('+json.dumps(bounds)+')',1)
s=s.replace('Item{Layout.preferredWidth:24;Layout.preferredHeight:24','Item{Layout.preferredWidth:28;Layout.preferredHeight:28')

mapping={'calcWidget':'calculator','gameModeWidget':'game'}
s=re.sub(r'(id:\s*"([^"]+)"[^\n]*?icon:\s*)"[^"]*"',lambda m:m[1]+'"settings-png/'+mapping.get(m[2],m[2])+'.png"',s)
s=s.replace('CFVI{anchors.fill:parent;visible:!!entry.modelData.icon;icon:entry.modelData.icon;gray:true}',"Image{anchors.fill:parent;source:Quickshell.shellDir+'/assets/icons/settings-png/'+(Theme.isLight ? 'light-':'')+entry.modelData.icon.split('/').pop();sourceSize:Qt.size(128,128);sourceClipRect:{const b=root.symbolBounds[entry.modelData.icon.split('/').pop()];return b ? Qt.rect(b[0],b[1],b[2],b[3]):Qt.rect(0,0,128,128)}\n      fillMode:Image.PreserveAspectFit;smooth:true;mipmap:true}")
s=re.sub(r"\s*Text\{[^\n]*visible:!entry.modelData.icon[^\n]*\}",'',s)
if 'import Quickshell\n' not in s:s='import Quickshell\n'+s
write(p,s)
p=root/'settingsapp/AppearanceControls.qml'
if not p.exists():
 matches=list(root.rglob('AppearanceControls.qml'));p=matches[0]
s=p.read_text();s=re.sub(r"Text\{(?:font.family:'SF Pro Text';)?anchors.centerIn:parent;text:'\+';font.pixelSize:20;color:Theme.textPrimary\}","Image{anchors.centerIn:parent;width:14;height:14;source:Quickshell.shellDir+'/assets/icons/settings-png/'+(Theme.isLight ? 'light-add.png':'add.png');sourceSize:Qt.size(128,128);sourceClipRect:Qt.rect(37,36,49,48);fillMode:Image.PreserveAspectFit;smooth:true}",s);s=s.replace("Text{anchors.centerIn:parent;text:'+';font.pixelSize:20;color:Theme.textPrimary}","Image{anchors.centerIn:parent;width:14;height:14;source:Quickshell.shellDir+'/assets/icons/settings-png/'+(Theme.isLight ? 'light-add.png':'add.png');sourceSize:Qt.size(128,128);sourceClipRect:Qt.rect(37,36,49,48);fillMode:Image.PreserveAspectFit;smooth:true;opacity:Theme.isLight ? .65:1}")
write(p,s)

# Render the large battery header from a supersampled PNG, not the 16px glyph path.
p=root/'ui/settings/pages/BatteryPage.qml';s=p.read_text()
needle="CFVI{anchors.centerIn:parent;icon:'notch/battery.svg';size:42;color:'#32d74b'}"
assert needle in s
s=s.replace(needle,"Image{objectName:'battery-status-icon';anchors.centerIn:parent;width:42;height:42;source:Quickshell.shellDir+'/assets/icons/settings-png/battery-status.png';sourceSize:Qt.size(256,256);fillMode:Image.PreserveAspectFit;smooth:true;mipmap:true}")
write(p,s)

# Use high-resolution PNGs for the small menu-bar controls too.
p=root/'ui/topbar/statusarea/StatusArea.qml';s=p.read_text()
for original,png in [('control-center.svg','controlcenter-menubar.png'),('ai.svg','assistant-menubar.png'),('search.svg','search-menubar.png')]:
 pattern=r'VectorImage \{(?:(?!\n            \}).)*?/assets/icons/'+re.escape(original)+r'(?:(?!\n            \}).)*?\n            \}'
 def raster(match):
  value=match[0].replace('VectorImage {','Image {',1).replace('/assets/icons/'+original,'/assets/icons/settings-png/'+png)
  value=value.replace('preferredRendererType: VectorImage.CurveRenderer','sourceSize: Qt.size(256,256); fillMode:Image.PreserveAspectFit; smooth:true; mipmap:true')
  if original=='control-center.svg':value=value.replace('width: 14','width: 16').replace('height: 14','height: 16')
  value=value.replace('layer.enabled: true','layer.enabled: true;layer.smooth:true;layer.textureSize:Qt.size(64,64)')
  return value
 s,count=re.subn(pattern,raster,s,flags=re.S)
 assert count==1,(original,count)
write(p,s)
