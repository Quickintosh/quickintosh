"""Final Settings presentation/localization pass, after every page generator."""
from pathlib import Path
import json,re,shutil,sys
root=Path(sys.argv[1]);here=Path(__file__).parent

def write(p,text):
 if p.is_symlink():p.unlink()
 elif p.exists():p.chmod(p.stat().st_mode|0o200)
 p.write_text(text)

def edit(rel,fn):
 p=root/rel
 if p.exists():write(p,fn(p.read_text()))

# One text inset per grouped card. Custom rows no longer disagree with SettingsRow.
edit('settingsapp/SettingsRow.qml',lambda s:s.replace('anchors.leftMargin:10;anchors.rightMargin:10','anchors.leftMargin:0;anchors.rightMargin:0').replace('text:root.label;', 'text:I18n.tr(root.label);').replace('text:root.description;', 'text:I18n.tr(root.description);').replace('text:root.buttonText;', 'text:I18n.tr(root.buttonText);').replace('TahoeButton{text:root.buttonText;', 'TahoeButton{text:I18n.tr(root.buttonText);'))
edit('settingsapp/SettingsCard.qml',lambda s:s.replace('text:root.title;', 'text:I18n.tr(root.title);').replace('text:root.footer;', 'text:I18n.tr(root.footer);'))
edit('ui/settings/pages/AppearanceControls.qml',lambda s:s.replace('implicitHeight:body.implicitHeight+28','implicitHeight:body.implicitHeight+32').replace('margins:14}spacing:12','margins:16}spacing:12').replace('text:tile.caption;', 'text:I18n.tr(tile.caption);'))
edit('components/TahoeButton.qml',lambda s:s.replace('text:control.text;', 'text:I18n.tr(control.text);'))
edit('components/TahoeCombo.qml',lambda s:s.replace('text:control.displayText;', 'text:I18n.tr(control.displayText);').replace('text:control.textAt(sourceIndex)', 'text:I18n.tr(control.textAt(sourceIndex))'))

# Native action footers do not need duplicate section labels or decorative icons.
p=root/'components/HotCornersSettings.qml'
if p.exists():write(p,(here/'HotCornersSettings.qml').read_text())
p=root/'settingsapp/CompositorPage.qml'
s=p.read_text();s=re.sub(r"SettingsCard\{title:I18n.tr\('Restore defaults'\);SettingsRow\{iconIndex:3;label:I18n.tr\('Restore defaults'\);kind:'button';buttonText:I18n.tr\('Restore…'\);available:root.canReset;onActivated:root.restoreDefaults\(\)\}\}", "RowLayout{Layout.fillWidth:true;Item{Layout.fillWidth:true}TahoeButton{objectName:'restore-compositor-defaults';text:I18n.tr('Restore Defaults');enabled:root.canReset;onClicked:root.restoreDefaults()}}",s);write(p,s)

# Only presentation properties are rewritten. Models/IDs/actions retain raw values.
literal=r'''("(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')'''
pattern=re.compile(r'(?P<prefix>\b(?:text|title|label|description|placeholderText|toolTipText|buttonText|caption|emptyText)\s*:\s*)'+literal)
qs_tr=re.compile(r'\bqsTr\(\s*'+literal+r'\s*\)')
for folder in ['settingsapp','ui/settings']:
 for p in (root/folder).rglob('*.qml'):
  text=p.read_text();updated=pattern.sub(lambda m:m['prefix']+'I18n.tr('+m[2]+')',text)
  updated=qs_tr.sub(lambda m:'I18n.tr('+m[1]+')',updated)
  if updated!=text:
   if 'import qs.services\n' not in updated:updated='import qs.services\n'+updated
   write(p,updated)

# Merge catalogs instead of regenerating them and losing later additions.
catalogs={lang:json.loads((root/'assets/i18n'/f'{lang}.json').read_text()) for lang in ['en','pt_BR','fr','es']}
for line in (Path(sys.argv[2]) if len(sys.argv)>2 else here.parent/'i18n/pt-BR.txt').read_text().splitlines():
 if line and not line.startswith('#'):
  key,value=line.split('|',1);catalogs['pt_BR'].setdefault(key,value);catalogs['en'].setdefault(key,key)
extra=json.loads((here/'translations.json').read_text())
for key,values in extra.items():
 for lang,value in values.items():catalogs[lang][key]=value
english=dict(catalogs['en'])
# Canonical English strings also address older French-keyed entries.
for key,canonical in english.items():
 if not isinstance(canonical,str):continue
 for lang,catalog in catalogs.items():catalog.setdefault(canonical,catalog.get(key,canonical) if lang!='en' else canonical)
aliases={}
for key,canonical in english.items():
 if not isinstance(canonical,str):continue
 for catalog in catalogs.values():
  alias=catalog.get(key)
  if isinstance(alias,str) and alias!=canonical:aliases.setdefault(alias,set()).add(canonical)
for key,value in catalogs['pt_BR'].items():
 if key in catalogs['en'] and isinstance(value,str) and value!=key:aliases.setdefault(value,set()).add(catalogs['en'][key])
for key,values in extra.items():
 for alias in values.values():
  if alias!=key:aliases.setdefault(alias,set()).add(key)
for alias,targets in aliases.items():
 if len(targets)!=1:continue
 canonical=next(iter(targets))
 for lang,catalog in catalogs.items():catalog.setdefault(alias,catalog.get(canonical,canonical))
for lang,catalog in catalogs.items():write(root/'assets/i18n'/f'{lang}.json',json.dumps(catalog,ensure_ascii=False,indent=1)+'\n')

# The root source can be copied again after the original Tahoe adapter. Keep the
# sidebar flush with the outer window at the final integration boundary.
edit('settings.qml',lambda s:s.replace('Layout.preferredWidth:248;Layout.fillHeight:true;Layout.margins:9;Layout.rightMargin:0;radius:16','Layout.preferredWidth:252;Layout.fillHeight:true;Layout.margins:0;Layout.rightMargin:0;radius:0').replace("color:window.nativeGlass ? (Theme.isLight ? '#b8e9e9ed':'#b828282d') : (Theme.isLight ? '#e9e9ed':'#28282d');border.width:1;border.color:Theme.isLight ? '#12000000':'#14ffffff'", "color:window.nativeGlass ? (Theme.isLight ? '#80e9e9ed':'#70202022') : (Theme.isLight ? '#e9e9ed':'#222326');border.width:0\n    Rectangle{anchors{right:parent.right;top:parent.top;bottom:parent.bottom}width:1;color:Theme.isLight ? '#16000000':'#12ffffff'}"))

# No rounded internal corner between the translucent sidebar and content pane.
edit('settings.qml',lambda s:s.replace("color:Theme.isLight ? '#fafafa':'#1c1c1e';radius:18\n    ColumnLayout", "color:Theme.isLight ? '#fafafa':'#1c1c1e';radius:0\n    ColumnLayout"))
for name in ['IconSettings.qml','NavigationSettings.qml']:
 edit('island-shelf/'+name,lambda s:s.replace("toggle.checked ? '#30d158':'#55555b'", "toggle.checked ? Theme.accent:Theme.isLight ? '#b9bbc2':'#62636a'"))

# Keep the native history controls; remove only the help button.
def refine_header_history(s):
 a=s.find("       RowLayout{spacing:2\n        TahoeButton{text:'‹'")
 if a>=0:
  b=s.index('       Text{Layout.fillWidth:true;text:window.query',a);s=s[:a]+s[b:]
 a=s.find("       RowLayout{spacing:6\n        TahoeButton{objectName:'settings-back'")
 if a>=0:
  b=s.index('       Text{Layout.fillWidth:true;text:window.query',a);s=s[:a]+s[b:]
 if "objectName:'settings-history'" not in s:
  s=s.replace('       Text{Layout.fillWidth:true;text:window.query',HEADER_NAV+'       Text{Layout.fillWidth:true;text:window.query',1)
 s=re.sub(r"       TahoeButton\{text:(?:I18n.tr\()?['\"]\?['\"](?:\))?;implicitWidth:28;onClicked:pageHelp.open\(\)\}\n",'',s)
 return s
HEADER_NAV="       Item {\n        objectName:'settings-history';Layout.preferredWidth:70;Layout.preferredHeight:32\n        BoxGlass{anchors.fill:parent;radius:16;color:Theme.isLight ? '#cfffffff':'#354b4c52';light:Theme.isLight ? '#aaffffff':'#65ffffff';rimStrength:.12}\n        Row{anchors.fill:parent\n         TahoeButton{objectName:'settings-back';navigationDirection:-1;width:35;height:32;padding:0;enabled:window.canBack;Accessible.name:I18n.tr('Back');background:Rectangle{anchors.fill:parent;anchors.margins:3;radius:13;color:parent.hovered || parent.down ? Theme.fillHover:'transparent'}onClicked:window.back()}\n         TahoeButton{objectName:'settings-forward';navigationDirection:1;width:35;height:32;padding:0;enabled:window.canForward;Accessible.name:I18n.tr('Forward');background:Rectangle{anchors.fill:parent;anchors.margins:3;radius:13;color:parent.hovered || parent.down ? Theme.fillHover:'transparent'}onClicked:window.forward()}\n        }\n       }\n"
edit('settings.qml',refine_header_history)
write(root/'components/TahoeButton.qml',(here/'TahoeButton.qml').read_text().replace('text:control.text;', 'text:I18n.tr(control.text);'))

# Final-source assertions: do not let subsequent adapters restore legacy actions.
p=root/'ui/settings/pages/RosaPage.qml'
s=p.read_text()
s=re.sub(r'TahoeButton\{text:I18n.tr\("Weather Settings…"\);onClicked:root.navigate\(\x27weather\x27\)\}', 'SettingsRow{objectName:"weather-settings-navigation";label:I18n.tr("Weather settings");kind:"navigate";onActivated:root.navigate("weather")}',s)
s=s.replace('SettingsRow{label:I18n.tr("Customize shelf");', 'SettingsRow{objectName:"customize-shelf-navigation";iconIndex:-1;label:I18n.tr("Customize shelf");')
assert 'TahoeButton{text:I18n.tr("Weather Settings…")' not in s
assert 'iconIndex:1;label:I18n.tr("Customize shelf")' not in s
write(p,s)

# Requested final visual contract: no lock glyph or dimming, grouped indexing rows,
# and the same pill reset treatment used by the island's ShelfButton.
p=root/'ui/settings/pages/LockScreenPage.qml';s=p.read_text().replace('iconIndex:2;', 'iconIndex:-1;');write(p,s)
p=root/'ui/settings/pages/SpotlightPage.qml';s=p.read_text()
s=re.sub(r'\s*property bool suppressSeparatorAfter:true','',s)
for key in ['incrementalMinutes','fullReindexHours']:
 index=s.index('ShellConfig.options.spotlight.indexing.'+key+' +')
 matches=list(re.finditer(r'(?:RowLayout|SettingsFormRow)\s*\{',s[:index]))
 if matches:
  start=matches[-1].end();s=s[:start]+'\n property bool suppressSeparatorAfter:true'+s[start:]
write(p,s)
for relative in ['ui/settings/pages/AppearancePage.qml','ui/settings/pages/LegacyAppearancePage.qml','settingsapp/CompositorPage.qml']:
 p=root/relative
 if not p.exists():continue
 s=p.read_text()
 if 'import qs.island_shelf' not in s:
  # ShelfButton is registered by the existing island-shelf module.
  s='import "'+('../' if relative.startswith('settingsapp/') else '../../../')+'island-shelf"\n'+s
 # Keep behavior and availability, replacing only neutral reset button styling.
 cursor=0
 while True:
  start=s.find('TahoeButton{',cursor)
  if start<0:break
  depth=1;end=start+len('TahoeButton{')
  while end<len(s) and depth:
   if s[end]=='{':depth+=1
   elif s[end]=='}':depth-=1
   end+=1
  block=s[start:end]
  if any(key in block for key in ['resetBlurParams','resetGlassElement','restore-compositor-defaults']):
   block=re.sub(r'background:Rectangle\{[^{}]*\}', '',block)
   block=block.replace('TahoeButton{','ShelfButton{',1).replace('highlighted:false;','')
   s=s[:start]+block+s[end:];cursor=start+len(block)
  else:cursor=end
 write(p,s)

# Keep blur reset inside the last blur card, not as a free-standing page action.
for relative in ['ui/settings/pages/AppearancePage.qml','ui/settings/pages/LegacyAppearancePage.qml']:
 p=root/relative
 if not p.exists():continue
 s=p.read_text();marker='    ShelfButton{Layout.alignment:Qt.AlignRight;text:I18n.tr("Réinitialiser le flou")'
 start=s.index(marker);depth=1;end=start+len('    ShelfButton{')
 while depth:
  if s[end]=='{':depth+=1
  elif s[end]=='}':depth-=1
  end+=1
 block=s[start:end]
 s=s[:start]+s[end:]
 # The immediately preceding closing brace belongs to the last ContentSection.
 section=s.rfind('ContentSection {',0,s.index('title: I18n.tr("Réglages du flou")'))
 close=section+len('ContentSection {');depth=1
 while depth:
  if s[close]=='{':depth+=1
  elif s[close]=='}':depth-=1
  close+=1
 close-=1
 s=s[:close]+block+'\n    '+s[close:]
 write(p,s)

# About is a first-class destination in addition to General's system links.
p=root/'settingsapp/catalog.json';items=json.loads(p.read_text())
for item in items:
 if item['id']=='about':item.pop('parent',None);item['group']=7
write(p,json.dumps(items,ensure_ascii=False,indent=2))

# The count and excluded application list are separate settings groups.
p=root/'ui/settings/pages/DockPage.qml';s=p.read_text()
pattern=r'(ContentSection\{title:I18n.tr\("Recent Applications"\)\s*)(ConfigSlider \{[^\n]*recentAppCount[^\n]*\})\s*Text \{[^\n]*Apps excluded from Recents[^\n]*\}'
s,count=re.subn(pattern,lambda m:m[1]+m[2]+'\n    }\n    ContentSection{title:I18n.tr("Apps excluded from Recents")\n',s)
assert count==1,('recent apps groups',count)
write(p,s)
