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

# Settings and the desktop are separate processes. A slider drag should not
# wait for the JSON write, file watcher and complete adapter reload per tick.
text = theme.read_text()
anchor = '    function glassValue(element, key) {'
assert text.count(anchor) == 1
text = text.replace(anchor, r'''    readonly property string glassSocket: Quickshell.env("XDG_RUNTIME_DIR") + "/quickintosh-glass-" + Quickshell.env("HYPRLAND_INSTANCE_SIGNATURE") + ".sock"
    property var previewGlass: null
    property bool sendingGlass: false
    signal glassEdited(string element, string key, real value)
    function receiveGlass(line) {
        try {
            const [element, key, value] = JSON.parse(line)
            if (!glassElements.some(item => item.id === element)) return
            const spec = elementSpecs.find(item => item.key === key)
            if (!spec || typeof value !== "number" || !isFinite(value)) return
            const next = Object.assign({}, previewGlass || {})
            next[element] = Object.assign({}, next[element] || {}, {[key]:Math.max(spec.min, Math.min(spec.max, value))})
            previewGlass = next
            expireGlass.restart()
        } catch (_) {}
    }
    Timer { id: expireGlass; interval: 350; onTriggered: root.previewGlass = null }

    function glassValue(element, key) {
        if (root.previewGlass) {
            const current = root.previewGlass[element]?.[key]
            if (current !== undefined) return current
            if (!root.glassOverridden(element, key) && root.previewGlass["*"]?.[key] !== undefined)
                return root.previewGlass["*"][key]
        }''', 1)
anchor = '        all[element][key] = value'
assert text.count(anchor) == 1
text = text.replace(anchor, '''        if (root.sendingGlass) {
            root.glassEdited(element, key, value)
            ShellConfig.deferGlassWrite()
        }
        all[element][key] = value''', 1)
theme.write_text(text)

shell = root/'shell.qml'
text = shell.read_text()
anchor = '    id: appRoot'
assert text.count(anchor) == 1
shell.write_text(text.replace(anchor, anchor + '''
    SocketServer {
        active: Quickshell.env("XDG_RUNTIME_DIR") !== ""
        path: Theme.glassSocket
        handler: Socket {
            parser: SplitParser { onRead: line => Theme.receiveGlass(line) }
        }
    }
''', 1))

settings = root/'settings.qml'
text = settings.read_text()
anchor = ' id:window'
assert anchor in text
settings.write_text(text.replace(anchor, anchor + r'''
 Binding { target: Theme; property: "sendingGlass"; value: true }
 Socket {
  id: glassStream
  path: Theme.glassSocket
  property string pending: ""
  function sendLatest() {
   if (!connected || !pending) return
   write(pending)
   flush()
   pending = ""
  }
  onConnectedChanged: if (connected) sendLatest()
  onError: pending = ""
 }
 Connections {
  target: Theme
  function onGlassEdited(element, key, value) {
   glassStream.pending = JSON.stringify([element, key, value]) + "\n"
   if (glassStream.connected) glassStream.sendLatest()
   else glassStream.connected = true
  }
 }
''', 1))

config = root/'services/ShellConfig.qml'
text = config.read_text()
anchor = 'Timer{id:configurationSave;interval:0;onTriggered:configFileView.writeAdapter()}'
assert anchor in text
config.write_text(text.replace(anchor, '''function deferGlassWrite() { glassWrite.restart() }
    Timer { id: glassWrite; interval: 90; onTriggered: configurationSave.restart() }
    Component.onDestruction: if (glassWrite.running) configFileView.writeAdapter()
    ''' + anchor, 1).replace('onAdapterUpdated: configurationSave.restart()', 'onAdapterUpdated: if (!glassWrite.running) configurationSave.restart()', 1))
