"""Final Settings presentation pass; retain existing actions and preference keys."""
from pathlib import Path
import sys,re,json,shutil
r=Path(sys.argv[1])
def edit(name,fn):
 p=r/name;p.write_text(fn(p.read_text()))
# Inspect complete QML objects, including nested anchors, before adding fonts.
def text_blocks(source):
 stack=[];result=[]
 for token in re.finditer(r'//[^\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|[{}]',source):
  if token[0]=='{':
   prefix=source[max(0,token.start()-90):token.start()]
   match=re.search(r'([A-Za-z_][\w.]*)\s*$',prefix)
   stack.append((token.end(),match[1] if match else ''))
  elif token[0]=='}' and stack:
   start,kind=stack.pop()
   if kind in ['Text','CFText']:result.append((start,token.start()))
 return result
for p in (r/'ui/settings/pages').glob('*.qml'):
 s=p.read_text()
 if p.name!='LockScreenPage.qml':
  for start,end in sorted(text_blocks(s),reverse=True):
   if 'font.family' not in s[start:end]:s=s[:start]+"font.family:'SF Pro Text';"+s[start:]
 p.write_text(s)
edit('settingsapp/SettingsContent.qml',lambda s:s.replace("Layout.preferredHeight:active ? 160:0", "Layout.preferredHeight:active ? (root.pageId==='about' ? 110:160):0"))
edit('ui/settings/pages/DockPage.qml',lambda s:s.replace('required property var modelData\n                Layout.fillWidth:true','required property var modelData\n                Layout.minimumHeight:48\n                Layout.fillWidth:true'))
edit('ui/settings/pages/LockScreenPage.qml',lambda s:re.sub(r'\s*CFText\s*\{\s*text: LockClockStyle.styleAt\(root.cfg.clockStyle\).name.*?\n            \}', '',s,flags=re.S).replace('width: Math.round(height * 16 / 10)','width: Math.min(parent.width,Math.round(height * 16 / 10))'))
# Navigation rows use the existing Settings action routes.
edit('ui/settings/pages/LockScreenPage.qml',lambda s:s.replace('TahoeButton{text:I18n.tr("Automatic Locking…");onClicked:root.navigate("auto-lock")}', "SettingsRow{label:I18n.tr('Automatic Locking');kind:'navigate';onActivated:root.navigate('auto-lock')}"))
edit('ui/settings/pages/RosaPage.qml',lambda s:s.replace('TahoeButton{text:I18n.tr("Customize shelf…");onClicked:Quickshell.execDetached(["quickintosh","ipc","call","shelf","open","8"])}', 'SettingsRow{label:I18n.tr("Customize shelf");kind:"navigate";onActivated:Quickshell.execDetached(["quickintosh","ipc","call","shelf","open","8"])}').replace('TahoeButton{text:I18n.tr("Weather Settings…");onClicked:SettingsLauncher.open(\'weather\')}', 'SettingsRow{label:I18n.tr("Weather settings");description:I18n.tr("Customize your weather preferences.");kind:"button";buttonText:I18n.tr("Configure…");onActivated:SettingsLauncher.open("weather")}'))
# Sampling status is independent of whether an earlier list is available.
edit('services/ShellConfig.qml',lambda s:s.replace('property var topConsumers: []','property var topConsumers: []\n    readonly property bool energyLoading:_sampleProc.running || energyFirstSample.running'))
p=r/'ui/settings/pages/BatteryPage.qml';s=p.read_text();a=s.index('    ContentSection {\n        title: I18n.tr("Utilisation énergétique")') if '    ContentSection {\n        title: I18n.tr("Utilisation énergétique")' in s else s.index(" ContentSection{title:I18n.tr('Energy Usage')");s=s[:a]+'''    SettingsCard {
        title: I18n.tr("Utilisation énergétique")
        Item {
            Layout.fillWidth:true;implicitHeight:84
            BusyIndicator {anchors.right:parent.right;y:-34;width:16;height:16;opacity:ShellConfig.energyLoading ? 1:0;running:ShellConfig.energyLoading}
            Column {anchors.fill:parent;spacing:0
                Repeater {model:ShellConfig.topConsumers
                    RowLayout {required property var modelData;width:parent.width;height:28;spacing:14
                        Text {Layout.fillWidth:true;text:modelData.name;color:Theme.textPrimary;font.family:'SF Pro Text';font.pixelSize:13;elide:Text.ElideRight}
                        Text {text:"CPU "+modelData.cpu.toFixed(1)+"% · RAM "+ShellConfig.formatMemory(modelData.rssMb);color:Theme.textSecondary;font.family:'SF Pro Text';font.pixelSize:12}
                    }
                }
            }
            Text {anchors.verticalCenter:parent.verticalCenter;visible:ShellConfig.topConsumers.length===0 && ShellConfig.energyLoading;text:I18n.tr('Searching for applications…');color:Theme.textSecondary;font.family:'SF Pro Text';font.pixelSize:13}
        }
    }
}
''';s='import QtQuick.Controls\nimport qs.settingsapp\n'+s;p.write_text(s)
# Every picker follows the same palette, including locally implemented choices.
for p in (r/'ui/settings/pages').glob('*.qml'):
 s=p.read_text().replace('"#18ffffff"',"(Theme.isLight ? '#10000000':'#18ffffff')")
 p.write_text(s)
p=r/'assets/i18n/pt_BR.json';d=json.loads(p.read_text());d.update({'Searching for applications…':'Buscando aplicativos…','Customize shelf':'Personalizar painel','Weather settings':'Configurações do clima','Customize your weather preferences.':'Personalize suas preferências do clima.','Configure…':'Configurar…'});p.write_text(json.dumps(d,ensure_ascii=False,indent=1)+'\n')

# Keep every direct form row aligned, including repeater delegates.
for name in ['SpotlightPage.qml','RosaPage.qml']:
 p=r/'ui/settings/pages'/name;s=p.read_text()
 s=s.replace('id: _aliasRow', 'id: _aliasRow;Layout.minimumHeight:48')
 s=re.sub(r'(\bTextInput\s*\{)',r"\1font.family:'SF Pro Text';",s)
 # Avoid duplicate font assignments introduced by earlier adapters.
 s=s.replace("font.family:'SF Pro Text';font.family:'SF Pro Text';", "font.family:'SF Pro Text';")
 p.write_text(s)
# The miniature media artwork follows exactly the preview wallpaper.
p=r/'ui/settings/pages/LockScreenPage.qml';s=p.read_text()
s=s.replace('SettingsRow{label:', 'SettingsRow{label:')
if 'import qs.settingsapp' not in s:s='import qs.settingsapp\n'+s
s=s.replace('TahoeButton{text:"Automatic Locking…";onClicked:root.navigate("auto-lock")}', "SettingsRow{label:I18n.tr('Automatic Locking');kind:'navigate';onActivated:root.navigate('auto-lock')}")
s=s.replace('text: I18n.tr("♪  Mini lecteur")', 'text: I18n.tr("Mini player")')
needle='                        Text {\n                            anchors.centerIn: parent\n                            text: I18n.tr("Mini player")'
s=s.replace(needle,'                        Image{anchors.left:parent.left;anchors.leftMargin:5;anchors.verticalCenter:parent.verticalCenter;width:20;height:20;source:root.previewPath ? Qt.url("file://"+encodeURI(root.previewPath)):"";fillMode:Image.PreserveAspectCrop;smooth:true}\n                        Text {\n                            anchors.centerIn: parent\n                            text: I18n.tr("Mini player")')
p.write_text(s)
# Restore retains its existing action and moves into the compact footer.
p=r/'settingsapp/CompositorPage.qml';s=p.read_text()
a=s.index('  TahoeButton {',s.index('ColumnLayout{id:body'));b=s.index('  SettingsCard{',a)
s=s[:a]+s[b:]
pos=s.rfind('\n }')
if pos<0:raise ValueError('compositor footer anchor missing')
s=s[:pos]+"\n SettingsCard{SettingsRow{label:I18n.tr('Restore defaults');kind:'button';buttonText:I18n.tr('Restore…');available:root.canReset;onActivated:root.restoreDefaults()}}\n"+s[pos:]
p.write_text(s)
# Descriptions sit outside their grouped controls.
p=r/'ui/settings/pages/SpotlightPage.qml';s=p.read_text()
for marker in ['Préfixe suivi', 'Désactive les', 'Turn off']:
 match=re.search(r'\s*CFText\s*\{[^{}]*'+marker+r'[^{}]*\}',s)
 if match:
  block=match[0];start=s.rfind('    ContentSection {',0,match.start());s=s[:match.start()]+s[match.end():];s=s[:start]+block+'\n'+s[start:]
p.write_text(s)

# Color rows use the common body font; popup surfaces follow the same theme.
edit('components/ColorSetting.qml',lambda s:s.replace("text:root.label;color:Theme.textPrimary;font.pixelSize:13", "text:root.label;color:Theme.textPrimary;font.family:'SF Pro Text';font.pixelSize:13"))
# All generated island option rows share the standard vertical rhythm.
edit('ui/settings/pages/RosaPage.qml',lambda s:s.replace('RowLayout {', 'SettingsFormRow {').replace('RowLayout{', 'SettingsFormRow{'))
# Settings shelf pickers must use the same popup and font as other settings.
p=r/'island-shelf/ShelfAppearance.qml';s=p.read_text().replace('ShelfChoice{manageHold:!root.settingsPage;', 'TahoeCombo{')
p.write_text(s)

# Give rows loaded by the island their own typography and aligned control column.
edit('ui/settings/pages/RosaPage.qml',lambda s:s.replace('font.pixelSize: 14','font.pixelSize: 13').replace('Layout.preferredWidth: 140','Layout.preferredWidth: 190'))

# Avoid inheriting the platform font from helper text or numeric editors.
for name in ['ui/settings/pages/TopBarPage.qml','ui/settings/pages/SpotlightPage.qml','ui/settings/pages/RosaPage.qml']:
 p=r/name;s=p.read_text();s=re.sub(r'font.pixelSize:\s*14', 'font.pixelSize:13',s);p.write_text(s)
# Caption text lives outside the group, including the system-action explanation.

# Constrain popup/field colors to neutral surfaces while preserving the accent.
for name in ['components/TahoeField.qml','components/TahoeButton.qml']:
 edit(name,lambda s:s.replace("'#30202028'", "'#272729'").replace("'#303f424c'", "'#2c2c2e'"))

assets=r/'assets/settings-polish';assets.mkdir(parents=True,exist_ok=True)
shutil.copyfile(Path(__file__).parent/'assets/navigation.png',assets/'navigation.png')
edit('ui/settings/pages/LockScreenPage.qml',lambda s:s.replace("label:I18n.tr('Automatic Locking');kind:","iconIndex:2;label:I18n.tr('Automatic Locking');kind:"))
edit('ui/settings/pages/RosaPage.qml',lambda s:s.replace('iconIndex:1;label:I18n.tr("Customize shelf");kind:', 'label:I18n.tr("Customize shelf");kind:'))
edit('settingsapp/CompositorPage.qml',lambda s:s.replace("label:I18n.tr('Restore defaults');kind:","iconIndex:3;label:I18n.tr('Restore defaults');kind:"))

# Composite editors need breathing room above and below their content.
p=r/'ui/settings/pages/SpotlightPage.qml';s=p.read_text()
s=s.replace('spacing: 10', 'spacing: 14')
s=s.replace('id: _aliasRow;Layout.minimumHeight:48', 'id: _aliasRow;Layout.minimumHeight:48')
s=s.replace('Layout.preferredHeight: 30', 'Layout.preferredHeight: 32')
p.write_text(s)

# Final geometry overrides earlier compact adapters: 12 px vertical breathing room.
edit('settingsapp/SettingsCard.qml',lambda s:s.replace('leftMargin:14;rightMargin:14','leftMargin:16;rightMargin:16'))
edit('settingsapp/SettingsRow.qml',lambda s:s.replace('description ? 60:44','description ? 64:48'))

# Navigation actions belong to named sections with the same page spacing.
p=r/'ui/settings/pages/DockPage.qml';s=p.read_text()
s=s.replace('    HotCornersSettings{}', '    HotCornersSettings{Layout.topMargin:0;Layout.bottomMargin:0}')
p.write_text(s)
# Restore action uses a named footer section as well.
edit('settingsapp/CompositorPage.qml',lambda s:s.replace("SettingsCard{SettingsRow{iconIndex:3;", "SettingsCard{title:I18n.tr('Restore defaults');SettingsRow{iconIndex:3;"))

# Semantic UI text roles: set both the family and size, including repeated labels.
for relative in ['ui/settings/pages/DockPage.qml','ui/settings/pages/TopBarPage.qml','ui/settings/pages/RosaPage.qml','ui/settings/pages/SpotlightPage.qml']:
 p=r/relative;s=p.read_text()
 s=re.sub(r"(\b(?:Text|CFText)\s*\{)([^{}]*)",lambda m:m[1]+("font.pixelSize:13;" if 'font.pixelSize' not in m[2] else '')+m[2],s)
 if relative.endswith('DockPage.qml'):
  s=s.replace('font.pixelSize:13;font.bold:true','font.pixelSize:12;font.weight:Font.DemiBold')
 p.write_text(s)
# A dedicated preview keeps framing and typography independent from real lock UI.
shutil.copyfile(Path(__file__).parent/'LockPreview.qml',r/'settingsapp/LockPreview.qml')
p=r/'settingsapp/qmldir';p.write_text(p.read_text()+'\nLockPreview LockPreview.qml\n')
p=r/'ui/settings/pages/LockScreenPage.qml';s=p.read_text();a=s.index('        Item {');b=s.index('\n    ContentSection {',a)
s=s[:a]+"""        LockPreview{
            wallpaper:root.previewPath ? Qt.url('file://'+encodeURI(root.previewPath)):''
            largeClock:root.cfg.clockLarge;notifications:root.cfg.showNotifications;mediaPlayer:root.cfg.showMediaPlayer
            clockStyle:root.cfg.clockStyle;clockWeight:root.cfg.clockWeight
        }
    }
"""+s[b:];p.write_text(s)

# Reference composition: preview cards have no extra form-row padding.
edit('ui/settings/pages/LockScreenPage.qml',lambda s:s.replace('title: I18n.tr("Aperçu")','title: I18n.tr("Aperçu");compactPreview:true',1))
shutil.copyfile(Path(__file__).parent/'assets/dock-reference.png',r/'assets/settings-polish/dock-reference.png')

shutil.copyfile(Path(__file__).parent/'assets/lock-reference.png',r/'assets/settings-polish/lock-reference.png')

shutil.copyfile(Path(__file__).parent/'assets/lock-detail-reference.png',r/'assets/settings-polish/lock-detail-reference.png')

shutil.copyfile(Path(__file__).parent/'assets/lock-controls.png',r/'assets/settings-polish/lock-controls.png')

# Navigation composition adapted from the MIT-licensed reference by Rickky at a4144b3.
shutil.copyfile(Path(__file__).parent/'SettingsNavigation.qml',r/'settingsapp/SettingsNavigation.qml')
p=r/'settingsapp/qmldir';p.write_text(p.read_text()+'\nSettingsNavigation SettingsNavigation.qml\n')
p=r/'settings.qml';s=p.read_text()
# Leave the reviewed native history control intact.
if "objectName:'settings-history'" not in s:
 a=s.index('       Item{\n        Layout.preferredWidth:70;Layout.preferredHeight:34')
 b=s.index('       Text{Layout.fillWidth:true;text:window.query',a)
 s=s[:a]+'''       SettingsNavigation{
         Layout.preferredWidth:66;Layout.preferredHeight:36
         canBack:window.canBack;canForward:window.canForward
         onBack:window.back();onForward:window.forward()
        }
 '''+s[b:]
s=s.replace('function navigate(id,record){','''function navigate(id,record){''')
s=s.replace("function onPagesChanged(){window.initialize()}","function onPagesChanged(){window.initialize()}")
s=s.replace("route=next;query='';search.text='';SettingsPreferences.lastPage=next", "route=next;query='';search.text='';SettingsPreferences.lastPage=next;Qt.callLater(()=>{const index=SettingsCatalog.sidebar.findIndex(p=>p.id===SettingsCatalog.parentPage(next));if(index>=0)sidebar.positionViewAtIndex(index,ListView.Contain)})")
p.write_text(s)

# Quickintosh's About groups adapted to actual Quickintosh/CachyOS information.
p=r/'settingsapp/SettingsContent.qml';s=p.read_text()
s=s.replace("}else if(pageId==='about'){", """}else if(pageId==='about'){
   result.push(card('Quickintosh',[
    info('Desktop','Quickintosh'),
    button('Configuration folder','Open…','folder',{target:Quickshell.env('HOME')+'/.config/quickintosh'})
   ]))""",1)
s=s.replace("Layout.preferredHeight:active ? (root.pageId==='about' ? 110:160):0", "Layout.preferredHeight:active ? (root.pageId==='about' ? 144:160):0")
s=s.replace("root.pageId==='about' ?", "root.pageId==='about' ?")
p.write_text(s)
# Consistent section hierarchy for each content page; retain prior row clearances.
p=r/'settings.qml';s=p.read_text().replace('Layout.preferredHeight:56','Layout.preferredHeight:52',1)
s=s.replace('RowLayout{anchors.fill:parent;anchors.leftMargin:24;anchors.rightMargin:24;spacing:13','RowLayout{anchors.fill:parent;anchors.leftMargin:12;anchors.rightMargin:22;spacing:16',1)
p.write_text(s)
p=r/'assets/i18n/pt_BR.json';d=json.loads(p.read_text());d.update({'Desktop':'Ambiente de trabalho','Settings interface':'Interface das configurações','macOS-inspired':'Inspirada no macOS','Configuration folder':'Pasta de configuração'});p.write_text(json.dumps(d,ensure_ascii=False,indent=1)+'\n')

shutil.copyfile(Path(__file__).parent/'AboutPage.qml',r/'settingsapp/AboutPage.qml')
p=r/'settingsapp/qmldir';p.write_text(p.read_text()+'\nAboutPage AboutPage.qml\n')
p=r/'settings.qml';s=p.read_text();needle='source:window.route===';assert needle in s;s=s.replace(needle,"source:window.route==='about' ? Quickshell.shellDir+'/settingsapp/AboutPage.qml':window.route===",1);p.write_text(s)

# Use one visible overflow indicator across legacy and native Settings pages.
shutil.copyfile(Path(__file__).parent/'SettingsScrollBar.qml',r/'settingsapp/SettingsScrollBar.qml')
p=r/'settingsapp/qmldir';p.write_text(p.read_text()+'\nSettingsScrollBar SettingsScrollBar.qml\n')
p=r/'ui/settings/widgets/ContentPage.qml';s=p.read_text()
a=s.index('    ScrollBar.vertical: ScrollBar {');b=s.index('\n    ColumnLayout {',a)
s=s[:a]+"    ScrollBar.vertical: SettingsScrollBar{parent:root;x:root.width-width;y:0;height:root.height;z:20}\n"+s[b:]
if 'import qs.settingsapp' not in s:s='import qs.settingsapp\n'+s
s=s.replace('contentHeight: _col.implicitHeight + 56','contentWidth:availableWidth\n    contentHeight: _col.implicitHeight + 56')
p.write_text(s)
for p in list((r/'settingsapp').glob('*.qml'))+list((r/'ui/settings/pages').glob('*.qml')):
 s=p.read_text()
 if re.search(r'\bScrollView\s*{',s) and 'ScrollBar.vertical:' not in s:
  s=re.sub(r'(\bScrollView\s*{)',r'\1\n ScrollBar.vertical:SettingsScrollBar{parent:root;x:root.width-width;y:0;height:root.height;z:20}',s,count=1)
  if 'import qs.settingsapp' not in s:s='import qs.settingsapp\n'+s
  p.write_text(s)
# Spacing contract: 18 px between sections, 24 px after the final content.
# Remove legacy empty spacer Items: each also created a second layout gap.
for p in (r/'ui/settings/pages').glob('*.qml'):
 s=p.read_text()
 s=re.sub(r'\bItem\s*{\s*Layout.fillWidth:\s*true\s*;?\s*Layout.preferredHeight:\s*20\s*;?\s*}', '',s)
 if p.name=='SpotlightPage.qml':
  for marker in ['Préfixe suivi', 'Désactive les']:
   s=re.sub(r'\bCFText\s*{[^{}]*'+marker+r'[^{}]*}', '',s)
 p.write_text(s)
edit('ui/settings/widgets/ContentPage.qml',lambda s:s.replace('contentHeight: _col.implicitHeight + 56','contentHeight: _col.y + _col.implicitHeight + 24'))
edit('settings.qml',lambda s:s.replace('Layout.bottomMargin:18;active:', 'Layout.bottomMargin:0;active:'))
edit('settingsapp/SettingsContent.qml',lambda s:s.replace('contentHeight:column.implicitHeight+40','contentHeight:column.y+column.implicitHeight+24'))
edit('ui/settings/pages/PrivacyIndicatorsPage.qml',lambda s:s.replace('contentHeight:content.implicitHeight+36','contentHeight:content.y+content.implicitHeight+24').replace('id:content;x:24;y:12;', 'id:content;x:24;y:16;').replace('width:root.availableWidth-48;spacing:22','width:root.availableWidth-48;spacing:18'))
for relative in ['settingsapp/CompositorPage.qml','settingsapp/NativeGlassPage.qml']:
 edit(relative,lambda s:s.replace('topPadding:8','topPadding:16').replace('bottomPadding:16','bottomPadding:24').replace('bottomPadding:20','bottomPadding:24').replace('width:root.availableWidth;spacing:20','width:root.availableWidth;spacing:18'))

# Newer main also bounds content width; retain that while using the same gaps.
edit('ui/settings/widgets/ContentPage.qml',lambda s:s.replace('contentHeight: _col.implicitHeight + 48','contentHeight: _col.y + _col.implicitHeight + 24').replace('spacing: 20','spacing: 18'))
edit('settingsapp/SettingsContent.qml',lambda s:s.replace('spacing:20','spacing:18'))

# Normalize legacy row text insets and label treatment alongside SettingsRow.
for relative in ['ui/settings/pages/DockPage.qml','ui/settings/pages/TopBarPage.qml']:
 p=r/relative
 if not p.exists():continue
 s=p.read_text()
 s=re.sub(r'font\.bold:\s*true', 'font.weight:Font.Normal',s)
 s=s.replace('font.pixelSize:12;font.weight:Font.DemiBold','font.pixelSize:13;font.weight:Font.Normal')
 s=s.replace('color: Theme.textSecondary','color: Theme.textPrimary')
 p.write_text(s)

# Navigation actions occupy a complete row, including legacy untranslated variants.
for p in (r/'ui/settings/pages').glob('*.qml'):
 s=p.read_text()
 s=re.sub(r'TahoeButton\{text:(?:I18n.tr\()?([\"\'])Weather Settings…\1\)?;onClicked:SettingsLauncher.open\(([\"\'])weather\2\)\}', 'SettingsRow{label:I18n.tr("Weather settings");kind:"navigate";onActivated:SettingsLauncher.open("weather")}',s)
 s=s.replace('label:I18n.tr("Weather settings");description:I18n.tr("Customize your weather preferences.");kind:"button";buttonText:I18n.tr("Configure…")','label:I18n.tr("Weather settings");kind:"navigate"')
 p.write_text(s)

# Reset actions use the same neutral outlined button as other Settings actions.
for relative in ['ui/settings/pages/AppearancePage.qml','ui/settings/pages/LegacyAppearancePage.qml']:
 p=r/relative
 if not p.exists():continue
 s=p.read_text()
 marker='    Rectangle {\n        Layout.preferredWidth: Math.max(150, _resetBlurLabel.implicitWidth + 24)'
 if marker in s:
  start=s.index(marker);end=s.index('\n    }',s.index('onClicked: Theme.resetBlurParams()',start))+6
  s=s[:start]+'''    TahoeButton{Layout.alignment:Qt.AlignRight;text:I18n.tr("Réinitialiser le flou");highlighted:false;onClicked:Theme.resetBlurParams()
        background:Rectangle{radius:9;color:parent.down ? Theme.fillHover:parent.hovered ? Theme.fillHover:'transparent';border.width:1;border.color:Theme.isLight ? '#20000000':'#28ffffff'}
    }'''+s[end:]
  p.write_text(s)

# Element reset was a separate legacy accent control; normalize it as well.
for relative in ['ui/settings/pages/AppearancePage.qml','ui/settings/pages/LegacyAppearancePage.qml']:
 p=r/relative
 if not p.exists():continue
 s=p.read_text()
 marker='        Rectangle {\n            Layout.preferredWidth: Math.max(190, _resetElementLabel.implicitWidth + 24)'
 if marker in s:
  start=s.index(marker);end=s.index('\n        }',s.index('onClicked: Theme.resetGlassElement(root.glassTarget)',start))+10
  s=s[:start]+'''        TahoeButton{objectName:'reset-glass-element';Layout.alignment:Qt.AlignRight;text:I18n.tr("Réinitialiser cet élément");highlighted:false;onClicked:Theme.resetGlassElement(root.glassTarget)
            background:Rectangle{radius:9;color:parent.hovered ? Theme.fillHover:'transparent';border.width:1;border.color:Theme.isLight ? '#20000000':'#28ffffff'}
        }'''+s[end:]
  p.write_text(s)
