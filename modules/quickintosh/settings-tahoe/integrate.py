"""Apply the Settings presentation after behavior and compatibility patches."""
from pathlib import Path
import re,shutil,sys,json
root=Path(sys.argv[1]);source=Path(__file__).parent
shutil.copytree(source/'previews', root/'assets/appearance-previews')
shutil.copyfile(source/'AppearanceControls.qml',root/'ui/settings/pages/AppearanceControls.qml')
p=root/'ui/settings/pages/LegacyAppearancePage.qml';s=p.read_text().replace('property bool advanced:false','readonly property bool advanced:appearanceControls.advanced')
s=s.replace('AppearanceControls{}','AppearanceControls{id:appearanceControls;onNavigate:page=>root.navigate(page)}')
s=s.replace('    id: root', '    id: root\n    signal navigate(string page)', 1)
s=s.replace('    TahoeButton{text:root.advanced ? "Hide advanced settings":"Advanced settings…";onClicked:root.advanced=!root.advanced}\n','')
s=s.replace('title: I18n.tr("Interface Scale")','title: I18n.tr("Interface Scale")\n        visible:root.advanced',1);p.write_text(s)
p=root/'settingsapp/SettingsCard.qml';s=p.read_text().replace('radius:12','radius:14').replace("'#252529'","'#25272a'");p.write_text(s)
p=root/'components/ColorSetting.qml';assert 'function open(){chooser.openFor(root.value)}' in p.read_text()
p=root/'assets/i18n/pt_BR.json';d=json.loads(p.read_text());d.update({'Auto':'Auto','Theme':'Tema','Icon & widget style':'Estilo de ícones e widgets','Custom color':'Cor personalizada','Color':'Cor','Transparent widgets':'Widgets transparentes'});p.write_text(json.dumps(d,ensure_ascii=False,indent=1)+'\n')

# Keep the same element IDs for existing per-surface overrides.
pages = root/'ui/settings/pages'
shutil.copyfile(source/'GlassFilters.qml', pages/'GlassFilters.qml')
with (pages/'qmldir').open('a') as registry:
    registry.write('\nGlassFilters GlassFilters.qml\n')
for name in ('AppearancePage.qml', 'LegacyAppearancePage.qml'):
    page = pages/name
    text = page.read_text()
    model = text.index('model: Theme.glassElements')
    start = text.rindex('        Flow {', 0, model)
    end = text.index('        Repeater {\n            model: Theme.elementSpecs', model)
    page.write_text(text[:start] + '''        GlassFilters {
            Layout.fillWidth: true
            selected: root.glassTarget
            onPicked: target => root.glassTarget = target
        }

''' + text[end:])

theme = root/'services/Theme.qml'
text = theme.read_text()
# Wi-Fi, notification and Control Center popovers use the legacy helper.
popup = text.index('    function popup(legacy) {')
end_popup = text.index('\n    }', popup) + len('\n    }')
text = text[:popup] + """    function popup(legacy) {
        return MenuBarMetrics.submenuFill
    }""" + text[end_popup:]
setter = '        all[element][key] = value'
assert text.count(setter) == 1
text = text.replace(setter, '''        // A new global tint also applies to previously customized menus.
        if (element === "*" && key === "tintAlpha" && all.menus)
            delete all.menus.tintAlpha
        all[element][key] = value''')
start = text.index('readonly property var glassElements: [')
end = text.index(']', start)
labels = {'*':'All', 'dock':'Dock', 'spotlight':'Spotlight', 'cc':'Control Center',
          'notifcenter':'Notifications', 'notifpopup':'Banners', 'osd':'OSD and alerts',
          'ai':'AI Assistant', 'menus':'Menus', 'power':'Power'}
ids = re.findall(r'id:\s*"([^"]+)"', text[start:end])
assert ids == list(labels), ids
rows = []
for key, label in labels.items():
    context = ', "glass"' if key == 'notifpopup' else ''
    rows.append(f'        {{ id: "{key}", name: I18n.tr("{label}"{context}) }}')
theme.write_text(text[:start] + 'readonly property var glassElements: [\n' + ',\n'.join(rows) + '\n    ' + text[end:])
