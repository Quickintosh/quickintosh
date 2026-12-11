"""Final offline catalogs and context-aware presentation after all feature adapters."""
from pathlib import Path
import ast,json,re,shutil,sys
root=Path(sys.argv[1]);here=Path(__file__).parent
catalogs=json.loads((here/'catalogs.json').read_text())
# Explicit short labels and contextual exceptions take precedence over imports.
for line in (here/'authored.tsv').read_text().splitlines():
 if not line or line.startswith('#'):continue
 key,pt,es=[value.replace('\\n','\n').replace('\\s',' ') for value in line.split('|')]
 catalogs['pt_BR'][key]=pt;catalogs['es'][key]=es;catalogs['en'].setdefault(key,key.split('::',1)[-1])
for code,entries in catalogs.items():
 p=root/'assets/i18n'/f'{code}.json';base=json.loads(p.read_text()) if p.exists() else {};base.update(entries)
 p.chmod(p.stat().st_mode|0o200) if p.exists() else None;p.write_text(json.dumps(base,ensure_ascii=False,indent=1)+'\n')
# Expose additions from the final authored review in every language.
for key in set(catalogs['pt_BR'])|set(catalogs['es']):catalogs['en'].setdefault(key,key.split('::',1)[-1])
p=root/'services/I18n.qml';p.chmod(p.stat().st_mode|0o200);shutil.copyfile(here/'I18n.qml',p)
# A single selected locale across both shell implementations. Translate keyed
# islands through their complete own tables, including nested plural/list forms.
source=json.loads((root/'rosa/lang/en.json').read_text())
def translate(value,code):
 if isinstance(value,str):return catalogs[code].get(value,value)
 if isinstance(value,list):return [translate(v,code) for v in value]
 if isinstance(value,dict):return {k:translate(v,code) for k,v in value.items()}
 return value
for code in ['pt_BR','es']:(root/'rosa/lang'/f'{code}.json').write_text(json.dumps(translate(source,code),ensure_ascii=False,indent=1)+'\n')
p=root/'rosa/services/I18n.qml';s=p.read_text();s=s.replace('readonly property string lang: Native.I18n.lang === "pt_BR" ? "pt_BR" : Prefs.language',"readonly property string lang:Native.I18n.lang\n    readonly property string localeName:Native.I18n.localeName")
s=s.replace('readonly property var codes: ["en", "ru"]','readonly property var codes: ["en", "ru", "pt_BR", "es"]')
s=s.replace('return spare !== undefined ? (root.lang === "pt_BR" && typeof spare === "string" ? Native.I18n.tr(spare) : spare) : key;', 'return spare !== undefined ? (typeof spare==="string" ? Native.I18n.tr(spare):spare):key;')
idx=s.rfind('}');s=s[:idx]+'''    FileView{path:root.dir+"pt_BR.json";blockLoading:true;onLoaded:root.absorb("pt_BR",text())}
    FileView{path:root.dir+"es.json";blockLoading:true;onLoaded:root.absorb("es",text())}
'''+s[idx:];p.chmod(p.stat().st_mode|0o200);p.write_text(s)
# Date/number presentation follows the chosen UI locale, not the login LANG.
# OS detection in I18n itself must remain independent to avoid a binding cycle.
for p in root.rglob('*.qml'):
 if p.name=='I18n.qml' or p.is_symlink():continue
 s=p.read_text()
 if 'Qt.locale()' not in s:continue
 if not re.search(r'^import qs\.(?:services|rosa\.services)\s*$',s,re.M):continue
 changed=s.replace('Qt.locale()','Qt.locale(I18n.localeName)')
 p.chmod(p.stat().st_mode|0o200);p.write_text(changed)
# State adjectives cannot share a translation with an action verb.
for code,opened in [('en','Open'),('pt_BR','Aberto'),('es','Abierto')]:
 p=root/'assets/i18n'/f'{code}.json';data=json.loads(p.read_text());data['state::Open']=opened;data['action::Open']={'en':'Open','pt_BR':'Abrir','es':'Abrir'}[code];p.write_text(json.dumps(data,ensure_ascii=False,indent=1)+'\n')

# Features added after the earlier localization pass still contain qsTr calls,
# but this shell does not install Qt .qm translators. Bind those labels to the
# same live catalog. This touches only presentation, never action IDs or paths.
string_literal=r'''("(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')'''
call=re.compile(r'\bqsTr\(\s*'+string_literal+r'\s*\)')
prop=re.compile(r'(?P<prefix>\b(?:text|title|placeholderText|accessibleLabel|toolTipText|label|tip)\s*:\s*)'+string_literal)
known=set(catalogs['en'])
for p in root.rglob('*.qml'):
 if p.name=='I18n.qml' or p.is_symlink():continue
 s=p.read_text();old=s
 def literal_label(m):
  try:value=ast.literal_eval(m[2])
  except (ValueError,SyntaxError):return m[0]
  return m['prefix']+'I18n.tr('+m[2]+')' if value in known else m[0]
 s=prop.sub(literal_label,s)
 s=call.sub(lambda m:'I18n.tr('+m[1]+')',s)
 if s==old:continue
 if not re.search(r'^import qs\.(?:services|rosa\.services)\s*$',s,re.M):
  lines=s.splitlines(True);indices=[i for i,line in enumerate(lines) if line.startswith('import ')]
  if not indices:continue
  lines.insert(max(indices)+1,'import qs.services\n');s=''.join(lines)
 p.chmod(p.stat().st_mode|0o200);p.write_text(s)
# Rosa's keyed API remains intact; legacy presentation literals share tr().
p=root/'rosa/services/I18n.qml';s=p.read_text().replace('    function t(key) {','    function tr(text,context){return Native.I18n.tr(text,context)}\n    function date(value,format){return Native.I18n.date(value,format)}\n    function t(key) {',1);p.write_text(s)

# The same English word names an action and two visual treatments. Give only
# material/style captions context; clearing conversations still reads "Limpar".
p=root/'ui/settings/pages/AppearanceControls.qml';s=p.read_text()
s=s.replace("{key:'clear',title:I18n.tr('Clear')}","{key:'clear',title:I18n.tr('Clear','style')}")
s=s.replace("choices:['Clear','Tinted']","choices:[I18n.tr('Clear','material'),'Tinted']")
p.write_text(s)
for name in ['settingsapp/SettingsContent.qml','settingsapp/NativeGlassPage.qml','settingsapp/CompositorPage.qml']:
 p=root/name
 if not p.exists():continue
 s=p.read_text()
 # These arrays contain display captions; backend preset keys remain lowercase.
 s=s.replace("['Clear','Tinted','Transparent']","[I18n.tr('Clear','material'),'Tinted','Transparent']")
 s=s.replace("['Automatic','Full Color','Clear','Tinted','Transparent']","['Automatic','Full Color',I18n.tr('Clear','style'),'Tinted','Transparent']")
 s=s.replace("['Tahoe','Clear','Subtle','Glass','High Contrast','Default']","['Tahoe',I18n.tr('Clear','material'),'Subtle','Glass','High Contrast','Default']")
 s=s.replace("['Default','Clear','Subtle','Glass','Tahoe-inspired','High contrast']","['Default',I18n.tr('Clear','material'),'Subtle','Glass','Tahoe-inspired','High contrast']")
 s=s.replace("['Follow global','No glass','Clear','Subtle','Glass','Tahoe-inspired','High contrast']","['Follow global','No glass',I18n.tr('Clear','material'),'Subtle','Glass','Tahoe-inspired','High contrast']")
 p.chmod(p.stat().st_mode|0o200);p.write_text(s)
# Long translated sidebar titles wrap inside their existing row allocation.
p=root/'settings.qml';s=p.read_text()
old="font.pixelSize:AppearanceState.sidebarFontSize;font.weight:entry.selected || modelData.id==='account' ? Font.DemiBold:Font.Normal;color:entry.selected ? 'white':Theme.textPrimary;elide:Text.ElideRight"
new="font.pixelSize:AppearanceState.sidebarFontSize;font.weight:entry.selected || modelData.id==='account' ? Font.DemiBold:Font.Normal;color:entry.selected ? 'white':Theme.textPrimary;wrapMode:Text.WordWrap;maximumLineCount:2"
assert s.count(old)==1;s=s.replace(old,new)
p.chmod(p.stat().st_mode|0o200);p.write_text(s)
# Allow a translated icon-style heading to occupy two lines inside its card.
p=root/'ui/settings/pages/AppearanceControls.qml';s=p.read_text()
s=s.replace("component Label:Text{color:Theme.textPrimary;font.family:'SF Pro Text';font.pixelSize:13;Layout.fillWidth:true}","component Label:Text{color:Theme.textPrimary;font.family:'SF Pro Text';font.pixelSize:13;Layout.fillWidth:true;wrapMode:Text.WordWrap}")
p.write_text(s)

# Quick Look composes file data with short presentation fragments. File names,
# MIME types, executable IDs and actual document contents remain untouched.
p=root/'quicklook/QuickLookWindow.qml';s=p.read_text()
s=s.replace("? 'Saving copy…':", "? I18n.tr('Saving copy…'):")
s=s.replace("text:'Trim '+window.info.name", "text:I18n.tr('Trim')+' '+window.info.name")
p.write_text(s)

# Use QML Date's locale+custom-format overload. Qt.formatDate's locale overload
# accepts a format enum rather than a custom pattern, and using the login locale
# leaves translated calendars/weekday captions in the wrong language.
for p in root.rglob('*.qml'):
 if p.name=='I18n.qml' or p.is_symlink():continue
 s=p.read_text();old=s
 s=re.sub(r'\bQt\.format(?:DateTime|Date|Time)\(', 'I18n.date(',s)
 if old==s:continue
 if not re.search(r'^import qs\.(?:services|rosa\.services)\s*$',s,re.M):
  lines=s.splitlines(True);indices=[i for i,line in enumerate(lines) if line.startswith('import ')]
  if not indices:continue
  lines.insert(max(indices)+1,'import qs.services\n');s=''.join(lines)
 p.chmod(p.stat().st_mode|0o200);p.write_text(s)
# Select singular/plural before substituting the count in live collections.
for name in ['services/ShelfState.qml','island-shelf/ActivitiesShelf.qml','island-shelf/TransformWindow.qml','island-shelf/FileTray.qml','island-shelf/HomeUtility.qml']:
 p=root/name;s=p.read_text()
 for plural,singular in [('%1 files','%1 file'),('%1 items','%1 item'),('%1 files ready','%1 file ready')]:
  pattern=re.compile(r"I18n\.tr\('"+re.escape(plural)+r"'\)\.arg\(([^()]+)\)")
  s=pattern.sub(lambda m:"I18n.plural('"+singular+"','"+plural+"',"+m[1]+").arg("+m[1]+")",s)
 p.chmod(p.stat().st_mode|0o200);p.write_text(s)
# Only owned fallback messages are localized; info values such as filenames,
# profile names, addresses, command output and account display names are data.
p=root/'settingsapp/SettingsContent.qml';s=p.read_text()
s=s.replace("? 'Local Account':", "? I18n.tr('Local Account'):")
s=s.replace("checked.checkedAt || 'Not checked'", "checked.checkedAt || I18n.tr('Not checked')")
s=s.replace("value==='' ? 'Not available':", "value==='' ? I18n.tr('Not available'):")
s=s.replace("+' available':", "+' '+I18n.tr('available'):")
p.write_text(s)
p=root/'ui/settings/pages/AiSettingsPage.qml';s=p.read_text().replace("text:root.showKey ? 'Hide':'Show'", "text:root.showKey ? I18n.tr('Hide'):I18n.tr('Show')");p.chmod(p.stat().st_mode|0o200);p.write_text(s)
p=root/'quicklook/QuickLookWindow.qml';s=p.read_text().replace('text:QuickLookState.error;', 'text:I18n.tr(QuickLookState.error);').replace('):QuickLookState.notice ||', '):I18n.tr(QuickLookState.notice) ||');p.write_text(s)
# At large UI scales, the event heading shares a row with two action buttons.
p=root/'island-shelf/IconSettings.qml';s=p.read_text();p.write_text(s)
# Event/icon slider captions must also fit in the normal floating settings width.
p=root/'island-shelf/IconSettings.qml';s=p.read_text().replace('Text{Layout.fillWidth:true;', 'Text{Layout.fillWidth:true;wrapMode:Text.WordWrap;');p.write_text(s)
# Generic controls display presentation strings supplied by callers. Reapplying
# a legacy alias can turn Spanish “Teclado” back into English “Keyboard” or
# interpret “Red” (Network) as the English color. Translate owned models once.
p=root/'settingsapp/SettingsContent.qml';s=p.read_text()
s=s.replace('label:I18n.tr(label),kind:', 'label:label,kind:')
s=s.replace("title:I18n.tr(title),rows:","title:title,rows:")
s=s.replace("buttonText:I18n.tr(caption)","buttonText:caption")
s=s.replace("choices:choices.map(value=>I18n.tr(value))", "choices:choices")
p.write_text(s)
# Legacy translated-key aliases must never translate an already localized word
# into a different language. Canonical English keys keep their intended meaning.
englishTable=json.loads((root/'assets/i18n/en.json').read_text())
for code in ['pt_BR','es']:
 p=root/'assets/i18n'/f'{code}.json';data=json.loads(p.read_text())
 for key in list(data):
  english=englishTable.get(key,key)
  if key!=english and english in data:data[key]=data[english]
 p.write_text(json.dumps(data,ensure_ascii=False,indent=1)+'\n')
p=root/'settingsapp/SettingsContent.qml';s=p.read_text().replace("const page=SettingsCatalog.page(id);return row(page.title,'navigate'", "const page=SettingsCatalog.rawPages.find(p=>p.id===id);return row(page.title,'navigate'");p.write_text(s)

p=root/'settings.qml';s=p.read_text().replace('text:I18n.tr(modelData.title)', 'text:modelData.title');p.write_text(s)

# Restore captions are factory arguments rather than text: properties; translate
# the owned literal at its source, not arbitrary user/device choice strings.
p=root/'settingsapp/SettingsContent.qml';s=p.read_text()
s=s.replace(",'Restore Original Settings','input-reset'",",I18n.tr('Restore Original Settings'),'input-reset'")
p.write_text(s)
