"""Apply the Settings presentation after behavior and compatibility patches."""
from pathlib import Path
import shutil,sys,json
root=Path(sys.argv[1]);source=Path(__file__).parent
shutil.copytree(source/'previews', root/'assets/appearance-previews')
shutil.copyfile(source/'AppearanceControls.qml',root/'ui/settings/pages/AppearanceControls.qml')
p=root/'ui/settings/pages/LegacyAppearancePage.qml';s=p.read_text().replace('property bool advanced:false','readonly property bool advanced:appearanceControls.advanced')
s=s.replace('AppearanceControls{}','AppearanceControls{id:appearanceControls}')
s=s.replace('    TahoeButton{text:root.advanced ? "Hide advanced settings":"Advanced settings…";onClicked:root.advanced=!root.advanced}\n','')
s=s.replace('title: I18n.tr("Interface Scale")','title: I18n.tr("Interface Scale")\n        visible:root.advanced',1);p.write_text(s)
p=root/'settingsapp/SettingsCard.qml';s=p.read_text().replace('radius:12','radius:14').replace("'#252529'","'#25272a'").replace('border.width:SettingsPreferences.accessibility.increaseContrast ? 2:1','border.width:SettingsPreferences.accessibility.increaseContrast ? 2:0');p.write_text(s)
p=root/'components/ColorSetting.qml';assert 'function open(){chooser.openFor(root.value)}' in p.read_text()
p=root/'assets/i18n/pt_BR.json';d=json.loads(p.read_text());d.update({'Auto':'Auto','Theme':'Tema','Icon & widget style':'Estilo de ícones e widgets','Custom color':'Cor personalizada','Color':'Cor','Transparent widgets':'Widgets transparentes'});p.write_text(json.dumps(d,ensure_ascii=False,indent=1)+'\n')
