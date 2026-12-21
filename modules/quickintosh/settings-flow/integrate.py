"""Apply after Settings icon annotation and the network and status panel adapters."""
from pathlib import Path
import json
import shutil
import sys

root = Path(sys.argv[1])
here = Path(__file__).parent


def change(source, before, after):
    if source.count(before) != 1:
        raise ValueError(f"Unexpected Settings source around {before!r}")
    return source.replace(before, after)


def install(directory, name):
    shutil.copyfile(here / (name + '.qml'), root / directory / (name + '.qml'))
    with (root / directory / 'qmldir').open('a') as f:
        f.write(f'\n{name} {name}.qml\n')


install('settingsapp', 'MenuIndicatorRow')
page = root / 'ui/settings/pages/TopBarPage.qml'
text = page.read_text()
start = text.index('    ContentSection {\n        title: I18n.tr("Éléments affichés")')
end = text.index('    ContentSection{title:I18n.tr("Menu bar background")', start)
rows = text[start:end].replace('ConfigSwitch {', 'MenuIndicatorRow {')
for old, new in [('Show Sound in Menu Bar', 'Sound'), ('Show Display in Menu Bar', 'Display'),
                 ('Show weather in menu bar', 'Weather')]:
    rows = change(rows, f'I18n.tr("{old}")', f'I18n.tr("{new}")')
# Place the list before the Workspace Manager preview.
workspace = text.index('    ContentSection {\n        title: I18n.tr("Workspace Manager")')
area = root / 'ui/topbar/statusarea/StatusArea.qml'
status = area.read_text()
config = root / 'services/ShellConfig.qml'
prefs = config.read_text()
fields = []
for key, rule, active in [
    ('showBluetooth', 'bluetoothActiveOnly', 'BluetoothState.devices.some(device => device.connected)'),
    ('showWifi', 'wifiActiveOnly', 'wifiIcon.online'),
    ('showEthernet', 'ethernetActiveOnly', '!!Wired.first?.connected'),
    ('volumeVisible', 'soundActiveOnly', 'AudioActivity.busy'),
]:
    fields.append(f'                property bool {rule}: false')
    bound = 'ShellConfig.options.topbar.' + key
    rows = change(rows, 'checked: ' + bound, f'rule: "{rule}"\n            checked: ' + bound)
    status = change(status, bound, f'({bound} && (!ShellConfig.options.topbar.{rule} || {active}))')
page.write_text(text[:workspace] + rows.rstrip() + '\n' + text[workspace:start] + text[end:])
area.write_text(status)
prefs = change(prefs, 'property JsonObject topbar: JsonObject {',
               '''property JsonObject wifiJoin: JsonObject {
                property bool notify: false
                property string personal: "never"
            }
            property JsonObject topbar: JsonObject {
''' + '\n'.join(fields))
config.write_text(prefs)

install('services', 'WifiJoinPolicy')
for name in ('wifi_profiles.py', 'wifi-policy.js'):
    shutil.copyfile(here / name, root / 'services' / name)
shell = root / 'shell.qml'
shell.write_text(change(shell.read_text(), '    id: appRoot', '    id: appRoot\n    WifiJoinPolicy {}'))
nm = root / 'services/NetworkManager.qml'
text = nm.read_text()
start = text.index('    Process {\n        id: _getKnown')
end = text.index('    component AccessPoint:', start)
profiles = (here / 'profiles.qml.inc').read_text().replace('@PYTHON@', sys.argv[2])
text = text[:start] + profiles + '\n' + text[end:]
text = change(text, '''        if (root.realNetworks.length || root.realKnown.length)
            _getKnown.running = true''', '''        if (!simulating && adapterPresent) profileBatch.restart()''')
text = change(text, 'property bool adapterPresent: false',
              'property bool adapterPresent: false\n    onAdapterPresentChanged: if (adapterPresent) refreshKnownNetworks()')
text = change(text, '_disconnect.command = ["nmcli", "connection", "down", root.active.ssid]', '''root.holdUntil = Date.now() + 300000
            manualPause.setText(String(root.holdUntil))
            const profile = root.savedWifi.find(p => p.ssid === root.active.ssid && p.active)
            _disconnect.command = ["nmcli", "connection", "down"].concat(profile ? ["uuid", profile.uuid] : [root.active.ssid])''')
text = change(text, 'root.detailsSSID    = ssid', '''root.detailsSSID    = ssid
        const profile = root.savedWifi.find(p => p.ssid === ssid && p.active)''')
text = change(text, '"connection", "show", ssid]', '"connection", "show"].concat(profile ? ["uuid", profile.uuid] : [ssid])')
nm.write_text(text)

page = root / 'ui/settings/pages/WifiPage.qml'
text = page.read_text()
text = change(text, ': !NetworkManager.networks.length ? NetworkManager.emptyMessage',
              ': !NetworkManager.wifiAvailable ? I18n.tr("No Wi-Fi adapter available")\n                        : !NetworkManager.networks.length ? NetworkManager.emptyMessage')
text = change(text, 'WifiSwitch {}', 'WifiSwitch { enabled: NetworkManager.wifiAvailable }')
text = change(text, '    id: root\n', '    id: root\n    signal navigate(string page)\n')
known = '    ContentSection {\n        title: I18n.tr("Réseau connu")'
text = change(text, known, """    ContentSection {
        SettingsRow {
            objectName: "wifi-mobile-hotspot"
            Layout.fillWidth: true
            label: I18n.tr("Mobile Hotspot")
            kind: "navigate"
            value: I18n.tr(Hotspot.active ? "On" : "Off")
            onActivated: root.navigate("hotspot")
        }
    }

""" + known)
start = text.index('        ConfigSwitch {\n            text: I18n.tr("Demander à rejoindre les réseaux")')
end = text.index('    function _signalIcon', start)
text = text[:start] + (here / 'wifi-choices.qml.inc').read_text() + text[end:]
text = change(text, '                    component DetailRow: RowLayout {', '''                    Repeater {
                        model: NetworkManager.savedWifi.filter(p => p.ssid === NetworkManager.detailsSSID && p.active)
                        delegate: PersonalProfile {
                            required property var modelData
                            profile: modelData
                            text: I18n.tr("Personal Hotspot")
                            description: ""
                        }
                    }
                    component DetailRow: RowLayout {''')
page.write_text(text)

# The settings search index predates the final indicator and Wi-Fi adapters.
catalog = root / 'settingsapp/catalog.json'
pages = json.loads(catalog.read_text())
for entry in pages:
    if entry['id'] == 'wifi':
        remove = {'Demander à rejoindre les réseaux', "Demander à rejoindre les points d'accès"}
        added = ['Ask to Join Networks', 'Join Personal Hotspots', 'Saved Networks']
    elif entry['id'] == 'menubar':
        remove = {'Show Display in Menu Bar', 'Show Sound in Menu Bar', 'Show weather in menu bar'}
        added = ['Display', 'Sound', 'Weather']
    else:
        continue
    entry['terms'] = [term for term in entry['terms'] if term not in remove]
    entry['terms'].extend(term for term in added if term not in entry['terms'])
catalog.write_text(json.dumps(pages, ensure_ascii=False, indent=1) + '\n')
