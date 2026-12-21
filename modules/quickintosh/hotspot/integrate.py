"""Add Mobile Hotspot: a Control Center control and a Settings page.

Runs last, after tahoe-ui, so it copies the final shape of an existing
one-cell control instead of matching text that later passes rewrite.
"""
from pathlib import Path
import json
import shutil
import sys

root = Path(sys.argv[1])
here = Path(__file__).parent


def edit(name, old, new):
    path = root / name
    text = path.read_text()
    if text.count(old) != 1:
        raise ValueError(f'{name}: expected one {old!r}')
    if path.is_symlink():
        path.unlink()
    else:
        path.chmod(path.stat().st_mode | 0o200)
    path.write_text(text.replace(old, new))


# The service: a NetworkManager helper and the state both processes share.
for name in ('hotspot.py', 'Hotspot.qml'):
    shutil.copyfile(here / name, root / 'services' / name)
edit('services/qmldir', 'singleton Wired Wired.qml', 'singleton Wired Wired.qml\nsingleton Hotspot Hotspot.qml')
# NetworkManager events (connection up or down, radio, devices) also change it.
edit('services/NetworkManager.qml', 'Wired.refresh();', 'Wired.refresh();Hotspot.refresh();')

# Control Center: a one-cell toggle in Connectivity, like Night Shift's.
shutil.copyfile(here / 'hotspot.png', root / 'assets/control-gallery/hotspot.png')
edit('services/ControlCatalog.qml',
     '{ id: "nightShiftWidget", title: I18n.tr("Night Shift"), icon: "notch/sunset.svg",                category: "display",      w: 1, h: 1, subtitle: "" }',
     '{ id: "nightShiftWidget", title: I18n.tr("Night Shift"), icon: "notch/sunset.svg",                category: "display",      w: 1, h: 1, subtitle: "" },\n'
     '        { id: "hotspotWidget", title: I18n.tr("Mobile Hotspot"), icon: "notch/radio.svg", category: "connectivity", w: 1, h: 1, subtitle: "" }')
edit('ui/topbar/statusarea/controlcenter/ControlPreview.qml', "nightShiftWidget:'nightshift'",
     "nightShiftWidget:'nightshift',hotspotWidget:'hotspot'")

cc = 'ui/topbar/statusarea/controlcenter/ControlCenter.qml'
text = (root / cc).read_text()
marker = text.index('values: ControlCatalog.instancesOfType("nightShiftWidget")')
start = text.rindex('                    Repeater {\n', 0, marker)
end = text.index('                    Repeater {\n', marker)
model = text[start:end]
tile = model.replace('nightShiftWidget', 'hotspotWidget')
for old, new in [
    ('enabled: NightShift.enabled', 'enabled: Hotspot.active || Hotspot.starting'),
    ('opacity: NightShift.available ? 1 : 0.45', 'opacity: Hotspot.available || Hotspot.active ? 1 : 0.45\n'
     '                                objectName: "control-hotspot"\n'
     '                                Accessible.role: Accessible.Button\n'
     '                                Accessible.name: I18n.tr("Mobile Hotspot")\n'
     '                                Accessible.description: Hotspot.summary\n'
     '                                Accessible.onPressAction: hotspotWidget.activate()\n'
     '                                Component.onCompleted: Hotspot.refresh()\n'
     '                                function openSettings() {\n'
     '                                    root.closing()\n'
     '                                    SettingsLauncher.open("hotspot")\n'
     '                                }\n'
     '                                // Like Windows: a hotspot that cannot start explains why in Settings.\n'
     '                                function activate() {\n'
     '                                    if (Hotspot.available || Hotspot.active) Hotspot.toggle()\n'
     '                                    else hotspotWidget.openSettings()\n'
     '                                }'),
    ('''                                CFVI {
                                    anchors.centerIn: parent
                                    size: 26
                                    icon: "notch/sunset.svg"
                                    color: NightShift.enabled ? Theme.accent : "#fff"
                                }''', '''                                GalleryPngIcon {
                                    anchors.centerIn: parent
                                    size: 27
                                    iconName: "hotspot"
                                    foreground: hotspotWidget.enabled ? Theme.accent : "#fff"
                                    opacity: Hotspot.busy ? 0.55 : 1
                                }'''),
    ('''                                    onClicked: NightShift.toggle()''',
     '''                                    acceptedButtons: Qt.LeftButton | Qt.RightButton
                                    onClicked: mouse => mouse.button === Qt.RightButton ? hotspotWidget.openSettings() : hotspotWidget.activate()'''),
]:
    if tile.count(old) != 1:
        raise ValueError(f'{cc}: Night Shift control changed near {old!r}')
    tile = tile.replace(old, new)
if 'NightShift' in tile:
    raise ValueError(f'{cc}: the copied control still refers to Night Shift')
text = text[:end] + tile + text[end:]
# The Wi-Fi tile says what the adapter is doing while it hosts the hotspot.
text = text.replace('NetworkManager.active?.ssid || I18n.tr("Non connecté")',
                    'NetworkManager.active?.ssid || (Hotspot.active ? I18n.tr("Mobile Hotspot") : I18n.tr("Non connecté"))', 1)
(root / cc).chmod((root / cc).stat().st_mode | 0o200)
(root / cc).write_text(text)

# Settings: its own page beside Wi-Fi, Bluetooth, Network and VPN, and a link
# from General > Sharing, where macOS keeps Internet Sharing.
path = root / 'settingsapp/catalog.json'
catalog = json.loads(path.read_text())
if not any(page['id'] == 'hotspot' for page in catalog):
    position = next(i for i, page in enumerate(catalog) if page['id'] == 'vpn') + 1
    catalog.insert(position, dict(
        id='hotspot', title='Mobile Hotspot', icon='../settings-png/hotspot.png', group=1,
        keywords='hotspot mobile personal tethering tether internet sharing share wifi wi-fi access point router '
                 'roteador compartilhar internet ponto de acesso roteamento compartir punto de acceso zona',
        terms=['Share my internet connection from', 'Share over', 'Network name', 'Network password',
               'Network band', 'Devices connected', 'Turn off when no devices are connected']))
path.chmod(path.stat().st_mode | 0o200)
path.write_text(json.dumps(catalog, ensure_ascii=False, indent=2))
edit('services/SettingsCatalog.qml', "['wifi','bluetooth','network','vpn','battery']",
     "['wifi','bluetooth','network','vpn','hotspot','battery']")

content = 'settingsapp/SettingsContent.qml'
edit(content, " property string pageId:'general'\n", """ property string pageId:'general'
 // The device list refreshes only while this page is on screen.
 readonly property bool hotspotShown:pageId==='hotspot' && visible && !!QsWindow.window?.visible
 onHotspotShownChanged:Hotspot.watch(hotspotShown)
 Component.onDestruction:if(hotspotShown)Hotspot.watch(false)
 Connections{target:Hotspot;function onErrorChanged(){if(Hotspot.error)SettingsState.error=Hotspot.error}}
""")
edit(content, "  }else if(pageId==='sound'){", """  }else if(pageId==='hotspot'){
   const h=Hotspot.state,bands=h.bands || {},on=Hotspot.active || Hotspot.starting,idle=!Hotspot.busy
   result.push(card('',[toggle('Mobile Hotspot',on,'hotspot',{description:Hotspot.summary,available:idle && (Hotspot.available || Hotspot.active)})]))
   if(h.reason==='dnsmasq' && !Hotspot.active)result.push(card('Required Component',[button('dnsmasq','Install…','hotspot-install',{description:Hotspot.reasonText,available:(h.installCommand || []).length>0})],'Install the package in the terminal that opens, then come back to this page.'))
   const pinned=!!h.sourceChoice
   result.push(card('Sharing',[
    choice('Share my internet connection from',Hotspot.sourceOptionLabels,Math.max(0,Hotspot.sourceOptions.indexOf(h.sourceChoice || '')),'hotspot-source',
     {description:pinned ? I18n.tr("If this connection drops, devices on the hotspot have no internet until it's back.")
      :h.source ? I18n.tr('Currently %1').arg(Hotspot.sourceLabel):'',available:idle}),
    info('Share over',Hotspot.adapterLabel)],
    pinned ? "If this connection drops, devices on the hotspot have no internet until it's back." : "Automatic follows this computer's internet connection. Sharing over Bluetooth isn't available."))
   result.push(card('Properties',[
    row('Network name','field',{value:h.ssid || '',action:'hotspot-ssid',maximumLength:32}),
    row('Network password','field',{value:h.password || '',action:'hotspot-password',maximumLength:63}),
    choice('Network band',['Any available','2.4 GHz','5 GHz'].map(b=>I18n.tr(b)),['any','2.4','5'].indexOf(h.band || 'any'),'hotspot-band',
     {description:bands['5']===false && bands['2.4'] ? I18n.tr("5 GHz isn't available on this adapter here."):''})
   ].map(r=>Object.assign(r,{available:idle && !!h.ssid})),'Other devices join with this name and password. Changes apply at once; connected devices need to reconnect.'))
   if(Hotspot.active)result.push(card('Devices connected',Hotspot.clients.length ? Hotspot.clients.map(c=>Object.assign(info(c.name || I18n.tr('Unknown device'),[c.ip,c.mac].filter(Boolean).join(' · ')),{id:c.mac})):[info('Devices connected',I18n.tr('No devices connected'))]))
   result.push(card('Power Saving',[toggle('Turn off when no devices are connected',h.autoOff!==false,'hotspot-auto-off',{description:I18n.tr('The hotspot turns off after 5 minutes without connected devices.'),available:idle && !!h.ssid})]))
  }else if(pageId==='sound'){""")
edit(content, "button('Network Folders','Open Finder…','folder',{target:'network:///'})",
     "nav('hotspot'),button('Network Folders','Open Finder…','folder',{target:'network:///'})")
edit(content, "  const commands={password:", """  if(name==='hotspot'){Hotspot.setEnabled(!!value);return}
  if(name==='hotspot-ssid'){Hotspot.configure({ssid:String(value)});return}
  if(name==='hotspot-password'){Hotspot.configure({password:String(value)});return}
  if(name==='hotspot-source'){const device=Hotspot.sourceOptions[value];if(device!==undefined)Hotspot.configure({source:device});return}
  if(name==='hotspot-band'){const band=['any','2.4','5'][value];if(band)Hotspot.configure({band:band});return}
  if(name==='hotspot-auto-off'){Hotspot.configure({autoOff:!!value});return}
  if(name==='hotspot-install'){const command=Hotspot.state.installCommand || [];if(command.length)SettingsState.open(['kitty','--hold','--title',I18n.tr('Install dnsmasq'),'-e'].concat(command));return}
  const commands={password:""")

# Labels in every shell language. Existing translations win.
translations = json.loads((here / 'translations.json').read_text())
for code in ('pt_BR', 'es', 'en'):
    path = root / 'assets/i18n' / f'{code}.json'
    data = json.loads(path.read_text())
    for key, values in translations.items():
        data.setdefault(key, key if code == 'en' else values[code])
    if path.is_symlink():
        path.unlink()
    else:
        path.chmod(path.stat().st_mode | 0o200)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n')
