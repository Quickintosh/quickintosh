"""Final Settings presentation pass; retain existing actions and preference keys."""
from pathlib import Path
import sys,re,json
r=Path(sys.argv[1])
def edit(name,fn):
 p=r/name;p.write_text(fn(p.read_text()))
# Wrappers participate as a whole row, rather than deciding from their one child.
for name in ['ui/settings/widgets/ConfigSwitch.qml','ui/settings/pages/ConfigSwitch.qml','ui/settings/widgets/ConfigSlider.qml']:
 edit(name,lambda s:s.replace("separator:true", "separator:true").replace("id:root", "id:root\n readonly property bool groupSeparator:{if(!parent)return false;const peers=parent.children.filter(i=>i.visible && i.height>0);return peers.indexOf(root)<peers.length-1}",1).replace("id:control;", "id:control;groupSeparator:root.groupSeparator;",1))
# Explicitly style legacy Text and CFText labels without replacing clock samples.
for p in (r/'ui/settings/pages').glob('*.qml'):
 s=p.read_text()
 if p.name!='LockScreenPage.qml':
  s=re.sub(r'\b(?:CFText|Text)\s*\{',lambda m:m[0]+"font.family:'SF Pro Text';" if 'font.family' not in s[m.end():s.find('}',m.end())] else m[0],s)
 p.write_text(s)
edit('settingsapp/SettingsContent.qml',lambda s:s.replace("Layout.preferredHeight:active ? 160:0", "Layout.preferredHeight:active ? (root.pageId==='about' ? 110:160):0"))
edit('ui/settings/pages/DockPage.qml',lambda s:s.replace('required property var modelData\n                Layout.fillWidth:true','required property var modelData\n                Layout.minimumHeight:48\n                Layout.fillWidth:true'))
edit('ui/settings/pages/LockScreenPage.qml',lambda s:re.sub(r'\s*CFText\s*\{\s*text: LockClockStyle.styleAt\(root.cfg.clockStyle\).name.*?\n            \}', '',s,flags=re.S).replace('width: Math.round(height * 16 / 10)','width: Math.min(parent.width,Math.round(height * 16 / 10))'))
# Navigation rows use the existing Settings action routes.
edit('ui/settings/pages/LockScreenPage.qml',lambda s:s.replace('TahoeButton{text:I18n.tr("Automatic Locking…");onClicked:root.navigate("auto-lock")}', "SettingsRow{label:I18n.tr('Automatic Locking');kind:'navigate';onActivated:root.navigate('auto-lock')}"))
edit('ui/settings/pages/RosaPage.qml',lambda s:s.replace('TahoeButton{text:I18n.tr("Customize shelf…");onClicked:Quickshell.execDetached(["quickintosh","ipc","call","shelf","open","8"])}', 'SettingsRow{label:I18n.tr("Customize shelf");kind:"navigate";onActivated:Quickshell.execDetached(["quickintosh","ipc","call","shelf","open","8"])}').replace('TahoeButton{text:I18n.tr("Weather Settings…");onClicked:SettingsLauncher.open(\'weather\')}', 'SettingsRow{label:I18n.tr("Weather settings");description:I18n.tr("Customize your weather preferences.");kind:"button";buttonText:I18n.tr("Configure…");onActivated:SettingsLauncher.open("weather")}'))
# Sampling status is independent of whether an earlier list is available.
edit('services/ShellConfig.qml',lambda s:s.replace('property var topConsumers: []','property var topConsumers: []\n    readonly property bool energyLoading:_sampleProc.running || energyFirstSample.running'))
p=r/'ui/settings/pages/BatteryPage.qml';s=p.read_text();a=s.index('    ContentSection {\n        title: I18n.tr("Utilisation énergétique")');s=s[:a]+'''    SettingsCard {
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
