"""Finish controls shared by the main shell, Settings and the shelf after their adapters."""
from pathlib import Path
import re
import shutil
import sys

root = Path(sys.argv[1])
here = Path(__file__).parent


def save(name, text):
    path = root / name
    if path.is_symlink():
        path.unlink()
    if path.exists():
        path.chmod(path.stat().st_mode | 0o200)
    path.write_text(text)


def edit(name, old, new):
    text = (root / name).read_text()
    if text.count(old) != 1:
        raise ValueError(f"{name}: expected one {old[:60]!r}, found {text.count(old)}")
    save(name, text.replace(old, new))


def section(name, start, end, replacement):
    text = (root / name).read_text()
    i = text.index(start)
    j = text.index(end, i + len(start))
    save(name, text[:i] + replacement + text[j:])


def import_controls(name):
    text = (root / name).read_text()
    i = text.index('import ')
    save(name, text[:i] + 'import qs.components as Tahoe\n' + text[i:])


shutil.copyfile(here / 'sidebar-mask.png', root / 'assets/icons/sidebar-mask.png')
for component in ('TahoeIndicator', 'TahoeSwitch', 'DisplayPanel'):
    shutil.copyfile(here / (component + '.qml'), root / 'components' / (component + '.qml'))
    with (root / 'components/qmldir').open('a') as f:
        f.write(f'\n{component} {component}.qml\n')

# Preserve every Switch's model, keyboard handling and toggled signal.
for name, owner in (
    ('settingsapp/SettingsRow.qml', 'control'),
    ('settingsapp/AudioShareDestination.qml', 'selectButton'),
    ('island-shelf/NavigationSettings.qml', 'toggle'),
    ('island-shelf/BatteriesShelf.qml', 'toggle'),
    ('island-shelf/IconSettings.qml', 'toggle'),
    ('island-shelf/ShelfAppearance.qml', 'shakeToggle'),
    ('rosa/overlays/IslandDashboard.qml', 'control'),
):
    import_controls(name)
    text = (root / name).read_text()
    m = re.search(r'indicator:\s*Rectangle\s*\{', text[text.index('Switch'):])
    start = text.index('Switch') + m.start()
    end = text.index('Switch') + m.end()
    depth = 1
    while depth:
        depth += (text[end] == '{') - (text[end] == '}')
        end += 1
    size = 'width:42;x:control.width-width' if 'IslandDashboard' in name else 'width:Math.min(46,' + owner + '.width)'
    text = text[:start] + 'indicator:Tahoe.TahoeIndicator{owner:' + owner + ';' + size + '}' + text[end:]
    if name.endswith('SettingsRow.qml'):
        text = text.replace("kind==='switch' ? 38", "kind==='switch' ? 46").replace('implicitWidth:38;implicitHeight:23','implicitWidth:46;implicitHeight:26')
    save(name, text)

for file in ('AiOptions', 'TransformWindow', 'DashboardToolShelf', 'CalendarEditor'):
    name = 'island-shelf/' + file + '.qml'
    import_controls(name)
    save(name, re.sub(r'\bSwitch\s*\{', 'Tahoe.TahoeSwitch{', (root / name).read_text()))

name = 'components/CFSwitch.qml'
save(name, (root / name).read_text().split('    indicator:')[0] + '''
    indicator: TahoeIndicator {
        owner: control
        width: control.switchWidth
        height: control.switchHeight
    }
}
''')
name = 'components/WifiSwitch.qml'
text = (root / name).read_text().split('    contentItem:')[0]
text = text.replace('AbstractButton {', 'TahoeSwitch {').replace('Accessible.checked: control.powered', 'checked: powered')
text = text.replace('onClicked: {', 'onToggled: {').replace('enableWifi(!powered)', 'enableWifi(checked)').replace('enabled = !powered', 'enabled = checked')
save(name, text + '    Binding { target: control; property: "checked"; value: control.powered; when: !control.down }\n}\n')
name = 'rosa/reusables/Switch.qml'
save(name, '''import QtQuick
import qs.components as Tahoe
import "../design"
import qs.rosa.services
Item {
    id: wrapper
    property bool checked: false
    property color tint: Colors.accent
    signal toggled(bool value)
    implicitWidth: 46
    implicitHeight: 26
    Tahoe.TahoeSwitch {
        anchors.fill: parent
        checked: wrapper.checked
        indicator: Tahoe.TahoeIndicator { owner: parent; accent: wrapper.tint; width: wrapper.width }
        onToggled: { wrapper.checked = checked; Sfx.flip(checked); wrapper.toggled(checked) }
    }
}
''')

folder = 'ui/topbar/statusarea/battery/'
shutil.copyfile(here / 'BatteryStatus.js', root / folder / 'BatteryStatus.js')
shutil.copytree(here / 'battery', root / 'assets/icons/battery', dirs_exist_ok=True)
for file in ['Battery.qml', 'BatteryPanel.qml']:
    name = folder + file
    edit(name, 'import Quickshell.Services.UPower', '''import Quickshell.Services.UPower
import "BatteryStatus.js" as BatteryStatus''')
    section(name, '    readonly property real batPercentage:', '    Item {' if file=='Battery.qml' else '    readonly property string powerSourceText:', '''    readonly property var charge: BatteryStatus.read(UPower.displayDevice, onBattery, ShellConfig.powerProfile === "power-saver")
    readonly property bool charging: charge.charging
    readonly property real batPercentage: charge.percent === null ? 0 : charge.percent / 100
''')
    edit(name, 'Math.round(root.batPercentage * 100) + "%"', 'root.charge.label')

name = folder + 'Battery.qml'
edit(name, 'import QtQuick.VectorImage', 'import QtQuick.Effects')
edit(name, 'visible: ShellConfig.options.topbar.batteryVisible', 'visible: ShellConfig.options.topbar.batteryVisible && charge.present')
edit(name, 'width:  16', 'width:  26')
section(name, '        VectorImage {', '        MouseArea {', '''        Image {
            anchors.centerIn: parent
            width: 26; height: 26
            source: "../../../../assets/icons/battery/" + root.charge.icon
            smooth: true
            mipmap: true
            layer.enabled: !root.charging
            layer.effect: MultiEffect {
                colorization: 1
                colorizationColor: root.charge.tint || TopBarStyle.colorFor(QsWindow.window ? QsWindow.window.screen : null,"right")
            }
        }

''')
edit('ui/topbar/statusarea/StatusArea.qml', 'visible:ShellConfig.options.topbar.batteryVisible', 'visible:batteryIcon.visible')

# Reserve an independent track for categories. The preview viewport, its
# scrollbar and its drag handlers remain owned by the original gallery.
gallery = 'ui/widgets/WidgetGallery.qml'
edit(gallery, 'width:ListView.view.width;height:35;radius:8', 'width:ListView.view.width-13;height:46;radius:9')
edit(gallery, 'Layout.fillWidth:true;Layout.fillHeight:true;clip:true;spacing:3', '''Layout.fillWidth:true;Layout.fillHeight:true;clip:true;spacing:1
        ScrollBar.vertical:GalleryScrollBar{objectName:"widget-category-scroll"}''')
edit(gallery, "root.category===modelData.type ? '#285b8cbe':categoryMouse.containsMouse ? '#16ffffff'", "root.category===modelData.type ? (Theme.isLight ? '#20000000':'#32ffffff'):categoryMouse.containsMouse ? (Theme.isLight ? '#10000000':'#16ffffff')")
edit(gallery, 'Layout.preferredWidth:204;Layout.minimumWidth:204;Layout.maximumWidth:204', 'Layout.preferredWidth:Math.min(224,panel.width*.29);Layout.minimumWidth:160;Layout.maximumWidth:224')
edit(gallery, 'id:panel;opacity:', '''id:panel
    transform:Translate{
     y:root.opened ? 0:panel.height+24
     Behavior on y{NumberAnimation{duration:RenderPolicy.ShellMotion.duration(175);easing.type:Easing.OutCubic}}
    }
    opacity:''')
control = 'ui/topbar/statusarea/controlcenter/ControlGallery.qml'
edit(control, 'height:Math.min(win.height-60,600)', 'height:Math.min(win.height-60,860)')
edit(control, 'width:Math.min(win.width-40,820)', 'width:Math.min(win.width-40,768)')
edit(control, 'id: flow', '''id: flow
                                    readonly property int columns: width >= 400 ? 3 : width >= 250 ? 2 : 1
                                    readonly property real cell: Math.floor((width-spacing*(columns-1))/columns)''')
edit(control, 'id: tile', '''id: tile
                                            width: Math.max(flow.cell,face.width)
                                            ''')
edit(control, 'id: face\n', 'id: face\n                                                anchors.horizontalCenter: parent.horizontalCenter\n')
edit(control, 'width: face.width', 'width: tile.width')

# Store only a short-lived origin in screen coordinates. Serialized entries
# contain their final position from freeSlot/snap, never animation state.
state = 'services/WidgetState.qml'
edit(state, 'function addWidget(zone, type, size, variant, theme) {', '''property var insertOrigins: ({})
    function recordOrigin(id, origin) {
        if (!origin) return
        insertOrigins[id] = origin
        expireOrigins.restart()
    }
    Timer { id: expireOrigins; interval: 900; onTriggered: root.insertOrigins = ({}) }
    function addWidget(zone, type, size, variant, theme, origin) {''')
edit(state, 'entry.x = p.x', '''const dims = root.desktopSize(entry)
            if (p.x+dims.w>root.areaWidth || p.y+dims.h>root.areaHeight ||
                root.collides(list, "", p.x, p.y, dims.w, dims.h)) return
            root.recordOrigin(entry.id, origin)
            entry.x = p.x''')
edit(state, 'list.push({ id: "w_" + Date.now(), type:', '''const newId = "w_" + Date.now()
        root.recordOrigin(newId, root.galleryDrag)
        list.push({ id: newId, type:''')
# The gallery is an overlay window. A desktop-only translation would
# travel behind it. Mirror the moving slot above the gallery until landing.
edit(gallery, '   id:win;visible:', '''   Component {
    id: flight
    WidgetView {
     required property var ownerSlot
     enabled:false
     z:999
     widgetData:ownerSlot ? Object.assign({},ownerSlot.spec,{id:"preview"}) : ({type:"clock",size:"s",id:"preview"})
     scale:ownerSlot ? ownerSlot.scale:1
     x:ownerSlot ? ownerSlot.landing.x-width/2+(1-ownerSlot.arrival)*ownerSlot.originX:0
     y:ownerSlot ? ownerSlot.landing.y-height/2+(1-ownerSlot.arrival)*ownerSlot.originY:0
    }
   }
   id:win;visible:''')
edit(gallery, 'else WidgetState.addWidget(...args)', '''else {
                 const p=face.mapToItem(win.contentItem,face.width/2,face.height/2)
                 WidgetState.addWidget(...args.concat([{x:p.x,y:p.y,screen:win.screen.name,scale:tile.previewScale,overlay:win.contentItem,factory:flight}]))
                }''')
desktop = 'ui/desktop/DesktopLayer.qml'
edit(desktop, 'id: slot\n', '''id: slot
                    property real arrival: 1
                    property point landing
                    property Item flightView:null
                    opacity: flightView ? 0 : 1
                    function finishFlight() {
                        if (flightView) flightView.destroy()
                        flightView=null
                    }
                    Component.onDestruction: finishFlight()
                    property real originX: 0
                    property real originY: 0
                    property real initialScale: 1
                    transform: Translate {
                        x: (1-slot.arrival)*slot.originX
                        y: (1-slot.arrival)*slot.originY
                    }
                    NumberAnimation {
                        id: appear
                        target: slot; property: "arrival"; from: 0; to: 1
                        duration: ShellMotion.duration(460)
                        onFinished: slot.finishFlight()
                        easing.type: Easing.BezierSpline
                        easing.bezierCurve: [0.24,0.05,0.18,1.06,1,1]
                    }
                    Component.onCompleted: {
                        const point=WidgetState.insertOrigins[slot.spec.id]
                        if (!point || !QsWindow.window || point.screen!==QsWindow.window.screen.name) return
                        delete WidgetState.insertOrigins[slot.spec.id]
                        const center=slot.mapToItem(QsWindow.window.contentItem,slot.width/2,slot.height/2)
                        if (appear.duration===0) return
                        landing=center
                        originX=point.x-center.x
                        originY=point.y-center.y
                        initialScale=point.scale || .93
                        if (point.factory && point.overlay)
                            flightView=point.factory.createObject(point.overlay,{ownerSlot:slot})
                        appear.start()
                    }
''')
edit(desktop, 'scale: slot.dragging ? 1.04 : 1','scale: slot.dragging ? 1.04 : slot.initialScale+(1-slot.initialScale)*slot.arrival')
edit(desktop, 'Behavior on scale {\n                        NumberAnimation', 'Behavior on scale {\n                        enabled: !appear.running\n                        NumberAnimation')

# Keep a single interactive panel. A new panel inherits the outgoing
# rectangle's live geometry, including when the pointer reverses direction.
service = 'services/StatusMenuState.qml'
edit(service, 'property var activeMenu:null', '''property var activeMenu:null
    property bool brightnessOpened:false
    property int brightnessX:0
    property bool switching: !!activeMenu && activeMenu.hasOwnProperty("surface")
    function openBrightness(x) {
        brightnessX = Math.round(x)
        brightnessOpened = !brightnessOpened
    }''')
edit(service, 'activeMenu=menu', '''if (menu.hasOwnProperty("surface")) {
            const box = previous && previous.surface
            menu.origin = box ? { x:box.x, w:box.width, h:box.height, anchor:previous.xPos } : null
            menu.enter()
        }
        activeMenu=menu''')
panel = 'ui/topbar/statusarea/StatusSubMenuWindow.qml'
edit(panel, 'property int xPos: 0', '''property int xPos: 0
    property Item surface:null
    property var origin:null
    property real progress:1
    function enter() {
        glide.stop()
        progress=1
        if (origin && ShellMotion.duration(190)>0) glide.start()
    }
    NumberAnimation {
        id:glide; target:root; property:"progress"; from:0; to:1
        duration:ShellMotion.duration(190); easing.type:Easing.OutCubic
    }''')
section(panel, '                    x:      Math.min(Math.max(root.xPos', '                    Behavior on height', '''                    Component.onCompleted: root.surface=menuContainer
                    readonly property real targetWidth:Math.min(screen.width-20,loader.item?.panelWidth || 320)
                    readonly property real targetX:Math.min(Math.max(root.xPos-targetWidth/2,10),screen.width-targetWidth-10)
                    readonly property real targetHeight:loader.item ? loader.item.implicitHeight : 0
                    function mix(start,end){return start+(end-start)*root.progress}
                    // A departing menu carries only its content. Follow the
                    // live destination to avoid two offset panel outlines.
                    readonly property var successor: !root.opened && StatusMenuState.switching &&
                        StatusMenuState.activeMenu !== root ? StatusMenuState.activeMenu : null
                    readonly property var follow: successor ? successor.surface : null
                    // A Wayland surface can lag its sibling by one frame.
                    // Stop painting the old contents once the new panel has appeared.
                    visible: !successor || successor.progress < .32
                    x: follow ? follow.x : root.origin ? mix(root.origin.x,targetX) : targetX
                    y: MenuBarMetrics.panelTop
                    width: follow ? follow.width : root.origin ? mix(root.origin.w,targetWidth) : targetWidth
                    height: follow ? follow.height : root.origin ? mix(root.origin.h,targetHeight) : targetHeight
                    clip: glide.running || !!successor
''')
edit(panel, 'color:MenuBarMetrics.menuFill;border.width:1;',
     'color:successor ? "transparent" : MenuBarMetrics.menuFill;border.width:successor ? 0:1;')
edit(panel, 'visible:!root.glassEnabled;', 'visible:!root.glassEnabled && !menuContainer.successor;')
edit(panel, 'item:root.glassEnabled ? menuContainer:null',
     'item:root.glassEnabled && root.opened ? menuContainer:null')
edit(panel, 'radius:      12', 'radius: Math.min(21, height/2)')
edit(panel, 'duration:ShellMotion.duration(160); easing.type:root.opened',
     'duration:menuContainer.successor ? ShellMotion.duration(125) : root.opened && root.origin ? 0 : ShellMotion.duration(160); easing.type:root.opened')
edit(panel, 'enabled: root.opened && panel.entered', 'enabled: !glide.running && root.opened && panel.entered')
edit(panel, 'property: "width"\n                        value:    menuContainer.width', '''property: "width"
                        value:    menuContainer.targetWidth
                    }
                    Binding {
                        target: loader.item
                        property: "opacity"
                        value: menuContainer.successor ? Math.max(0,1-menuContainer.successor.progress/.32) :
                               root.opened && root.origin ? root.progress : 1
                        when: !!loader.item''')
edit('services/ShellConfig.qml', 'property bool volumeVisible:true',
     'property bool brightnessVisible:false\n                property bool volumeVisible:true')
edit('ui/settings/pages/TopBarPage.qml', '        ConfigSwitch {\n            objectName: "menubar-volume-visibility"', '''        ConfigSwitch {
            objectName: "menubar-brightness-visibility"
            text: I18n.tr("Show Display in Menu Bar")
            checked: ShellConfig.options.topbar.brightnessVisible
            onToggled: value => ShellConfig.options.topbar.brightnessVisible = value
        }

        ConfigSwitch {
            objectName: "menubar-volume-visibility"''')
volume = 'ui/topbar/statusarea/volume/VolumePanel.qml'
edit(volume, 'id: volSlider', 'id: volSlider; autoHideHandle:true')
edit(volume, 'font.pixelSize: 15', 'font.pixelSize: 13')
edit(volume, '        Rectangle {\n            Layout.fillWidth: true\n            height: 1\n            color: "#20ffffff"\n        }\n\n        ColumnLayout {', '''        Rectangle {
            visible: root.outputs.length > 1
            Layout.fillWidth: true
            height: 1
            color: "#20ffffff"
        }

        ColumnLayout {
            visible: root.outputs.length > 1''')
area = 'ui/topbar/statusarea/StatusArea.qml'
edit(area, 'assistant-menubar.png")\n                sourceSize: Qt.size(256,256)', '''assistant-menubar.png")
                sourceSize: Qt.size(128,128)''')
# Keep the sharing badge adjacent to the display control, even with BT devices.
sharing = '''        ScreenSharingIndicator {
            Layout.alignment: Qt.AlignVCenter
            hostWindow: root.hostWindow
        }'''
edit(area, sharing, sharing + '''
        Item {
            objectName: "menubar-target-brightness"
            visible: ShellConfig.options.topbar.brightnessVisible
            onVisibleChanged: if (!visible) StatusMenuState.brightnessOpened=false
            implicitWidth: 17 + 2 * MenuBarMetrics.controlPadding
            implicitHeight: MenuBarMetrics.controlHeight
            Layout.alignment: Qt.AlignVCenter
            Accessible.role: Accessible.Button
            Accessible.name: I18n.tr("Display")
            function toggle(){StatusMenuState.openBrightness(mapToItem(null,width/2,0).x)}
            Accessible.onPressAction: toggle()
            GalleryPngIcon {
                anchors.centerIn: parent; iconName: "desktop_mac"; size: 17
                foreground: TopBarStyle.colorFor(QsWindow.window ? QsWindow.window.screen:null,"right")
            }
            MouseArea {anchors.fill:parent;onClicked:parent.toggle()}
            BarMenuHighlight {
                active: StatusMenuState.brightnessOpened
                height: 21
                color: Theme.isLight ? "#31000000" : "#42ffffff"
            }
        }
'''.rstrip())
for key in ('volume', 'battery', 'wifi', 'bluetooth', 'ethernet', 'brightness'):
    marker = re.search(r'objectName:\s*"menubar-target-' + key + r'(?:Opened)?"', (root/area).read_text())[0]
    action = 'parent.toggle()' if key == 'brightness' else 'root.toggle' + key.capitalize() + '(parent.mapToItem(null,parent.width/2,0).x)'
    active = 'StatusMenuState.brightnessOpened' if key == 'brightness' else 'StatusMenuState.openedPanels.'+key+'Opened'
    edit(area, marker, marker + '''
            HoverHandler {
                onHoveredChanged: if (hovered && StatusMenuState.switching && !''' + active + ''') {
                    ''' + action + '''
                }
            }''')
edit('shell.qml', 'batteryOpened || volumeOpened || NotchState.expanded', 'batteryOpened || volumeOpened || StatusMenuState.brightnessOpened || NotchState.expanded')
edit('shell.qml', 'appRoot.volumeOpened      = false', 'appRoot.volumeOpened      = false\n            StatusMenuState.brightnessOpened=false')
edit('shell.qml', '    StatusSubMenuWindow {\n        opened: appRoot.wifiOpened', '''    StatusSubMenuWindow {
        opened: StatusMenuState.brightnessOpened
        xPos: StatusMenuState.brightnessX
        onCloseRequested: StatusMenuState.brightnessOpened=false
        contentComponent: Component { DisplayPanel {} }
    }
    StatusSubMenuWindow {
        opened: appRoot.wifiOpened''')

# Apply last so that the host and the standalone Settings process use the
# same catalogue and the same compiled palette.
import json
shutil.copyfile(here/'iridescence.jpg', root/'assets/control-gallery/iridescence.jpg')
for symbol in (here/'symbols').glob('*.png'):
    shutil.copyfile(symbol, root/'assets/control-gallery'/symbol.name)
for folder in ['settingsapp','ui/settings']:
    for path in (root/folder).rglob('*.qml'):
        before = path.read_text()
        after = re.sub(r"""(['"])#(?:ffffff|f5f5f7|f7f7fa)\1\s*:\s*(['"])#(?:2b2b2d|29292e)\2""",
                       "'#f2f2f4':'#19191b'", before)
        # Limit text capsules to Settings. Other shell surfaces share the base component.
        after = re.sub(r'\b(?:TahoeButton|ShelfButton)\s*\{', 'TahoeButton { settingsAction:true;', after)
        if after != before:
            save(path.relative_to(root), after)
spot = 'ui/topbar/statusarea/spotlight/SpotlightWindow.qml'
save(spot, (root/spot).read_text().replace('return "Spotlight Search"', '''return "Spotlight " + I18n.tr("Search")'''))
for kind in ('Switch','Slider'):
    edit('ui/settings/widgets/Config'+kind+'.qml', ' id:root', ' id:root\n property alias routeIcon:control.routeIcon')
edit('components/ColorSetting.qml', ' property bool compact:false', ''' property bool compact:false
 property string routeIcon:""
 Image{visible:!!root.routeIcon;Layout.preferredWidth:22;Layout.preferredHeight:22;source:visible ? Quickshell.shellDir+"/assets/icons/settings/"+root.routeIcon : "";mipmap:true}''')
page='ui/settings/pages/TopBarPage.qml'
icons = iter('menubar bluetooth wifi network displays sound controlcenter menubar controlcenter ai spotlight datetime calendar notifications battery battery-status battery wallpaper appearance appearance corners general effects effects appearance appearance menubar menubar'.split())
def decorate(match):
    icon = next(icons)
    if icon=='calendar': icon='datetime'
    if icon=='corners': icon='desktop'
    if not (root/'assets/icons/settings-png'/(icon+'.png')).is_file():
        raise ValueError('Missing menu art '+icon)
    source='../settings-png/'+icon+'.png'
    if match[1]=='SettingsFormRow':
        return match[0]+'''\n            SettingsSidebarIcon{Layout.preferredWidth:22;Layout.preferredHeight:22;source:Quickshell.shellDir+"/assets/icons/settings/'''+source+'"}'
    return match[0]+' routeIcon:"'+source+'";'
decorated = re.sub(r'\b(SettingsRow|ConfigSwitch|ConfigSlider|ColorSetting|SettingsFormRow)\s*\{',decorate,(root/page).read_text())
assert next(icons,None) is None
save(page,decorated)

defaults=json.loads((root/'quickintosh-defaults/shell-config.json').read_text())
config='services/ShellConfig.qml'
text=(root/config).read_text()
start=text.index('property list<var> items: [',text.index('property JsonObject controlCenter:'))
end=text.index(']',start)+1
save(config,text[:start]+'property list<var> items: '+json.dumps(defaults['controlCenter']['items'])+text[end:])
catalog='services/ControlCatalog.qml'
edit(catalog,'    readonly property var controls: ExtraControls.entries.concat([','''    readonly property var controls: ExtraControls.entries.concat([
        {id:"mirrorWidget",title:I18n.tr("Screen Mirroring"),icon:"settings-png/shareWidget.png",category:"screen",w:1,h:1,subtitle:""},''')
edit('ui/topbar/statusarea/controlcenter/ControlPreview.qml',"stageManagerWidget:'stageManager'", "mirrorWidget:'mirror',stageManagerWidget:'stageManager'")
cc='ui/topbar/statusarea/controlcenter/ControlCenter.qml'
edit(cc,'color: (boxbutton.hoverFx &&', 'color: boxbutton.isPressed && !boxbutton.editing ? "#990078ff" : (boxbutton.hoverFx &&')
edit(cc,'color: root.wifiOn ? Theme.accent : "#fff"', 'color: root.wifiOn ? "#007aff" : "#fff"')
edit(cc,'color: btWidget.enabled ? Theme.accent : "#fff"', 'color: btWidget.btOn ? "#007aff" : "#fff"')
edit(cc,"size: 30; iconName: 'phone'","size: 30; iconName: 'wifi_tethering'")
edit(cc,'values: ControlCatalog.instancesOfType("shareWidget")','''values: ControlCatalog.instancesOfType("mirrorWidget")
                            objectProp: "uid"
                        }
                        delegate: BoxButton {
                            id: mirrorButton
                            required property var modelData
                            widgetId: modelData.uid
                            xPos: root.packedX(widgetId)
                            yPos: root.packedY(widgetId)
                            width: root.box; height: root.box; radius: width/2
                            hideCause: root.subOpened || root.playerExpanded || root.playerClosing
                            Accessible.role: Accessible.Button
                            Accessible.name: I18n.tr("Screen Mirroring")
                            function openOutputs() {
                                root.closing()
                                SettingsLauncher.open("displays")
                            }
                            Accessible.onPressAction: openOutputs()
                            GalleryPngIcon { anchors.centerIn: parent; size: 30; iconName: "mirror"; foreground: "white" }
                            MouseArea {
                                anchors.fill: parent
                                onClicked: mirrorButton.openOutputs()
                                onPressed: mirrorButton.isPressed=true
                                onReleased: mirrorButton.isPressed=false
                                onCanceled: mirrorButton.isPressed=false
                            }
                        }
                    }
                    Repeater {
                        model: ScriptModel {
                            values: ControlCatalog.instancesOfType("shareWidget")''')
page='ui/settings/pages/ControlCenterPage.qml'
edit(page,'{ id: "stageManagerWidget",','''{ id:"mirrorWidget",name:I18n.tr("Screen Mirroring"),icon:"settings-png/shareWidget.png",locked:false },
        { id: "stageManagerWidget",''')
# Legacy controls/shareWidget.png depicts stacked screens. The capture action
# uses the existing viewfinder, while mirroring keeps the stacked screens.
edit(page, "'controls/'+entry.modelData.id", """'controls/'+({
       mirrorWidget:'shareWidget', shareWidget:'stageWidget'
      }[entry.modelData.id] || entry.modelData.id)""")
edit(page,'ids:["wifiWidget","btWidget","adWidget","shareWidget"]','ids:["wifiWidget","btWidget","adWidget","mirrorWidget","shareWidget"]')
edit(page,'I18n.tr("Partage d\'écran")','I18n.tr("Capture Monitor")')
edit('ui/topbar/statusarea/ScreenSharingIndicator.qml','source: Qt.resolvedUrl("sharing-display.svg")','''source: Quickshell.shellDir + "/assets/control-gallery/screen_share.png"
        layer.enabled:true
        layer.effect:ColorOverlay{color:"white"}''')
edit('ui/topbar/statusarea/ScreenSharingIndicator.qml','import QtQuick.Controls','import QtQuick.Controls\nimport Qt5Compat.GraphicalEffects')

# Add presentations to existing widget types. Stored ids, editor options and
# the user's weather provider stay intact.
shutil.copyfile(here/'ZoneDial.qml',root/'ui/widgets/types/ZoneDial.qml')
registry='services/WidgetRegistry.qml'
edit(registry, "if(type==='clock')return [", """if(type==='worldclock')return [
            {size:'m',variant:'',label:I18n.tr('World Clock')},
            {size:'l',variant:'',label:I18n.tr('World Clock')},
            {size:'s',variant:'cityNumbers',label:I18n.tr('City')+' I'},
            {size:'m',variant:'cityNumbers',label:I18n.tr('City')+' I'},
            {size:'s',variant:'cityIndices',label:I18n.tr('City')+' II'},
            {size:'m',variant:'cityIndices',label:I18n.tr('City')+' II'},
            {size:'s',variant:'cityQuarter',label:I18n.tr('City')+' III'},
            {size:'s',variant:'cityDigital',label:I18n.tr('Digital')}
        ]
        if(type==='clock')return [
            {type:'clock',size:'s',variant:'numbered',label:I18n.tr('Clock')+' I'},
            {type:'clock',size:'s',variant:'indices',label:I18n.tr('Clock')+' II'},
            {type:'clock',size:'s',variant:'quarter',label:I18n.tr('Clock')+' III'},
            {type:'personalclock',size:'m',variant:'glass',label:I18n.tr('Liquid Glass')},""")
edit(registry,'file: "WorldClockWidget", sizes: ["m", "l"]','file: "WorldClockWidget", sizes: ["s", "m", "l"]')
edit('ui/widgets/types/ClockWidget.qml','visible: root.variant !== "digital"', '''visible: root.variant==="analog" || !root.variant''')
edit('ui/widgets/types/ClockWidget.qml','    id: root','''    id: root
    Loader {
        anchors.fill: parent
        active: ["numbered","indices","quarter"].includes(root.variant)
        sourceComponent: ZoneDial {localClock:true;face:root.variant;ink:root.look?.primary || Theme.textPrimary}
    }''')
world='ui/widgets/types/WorldClockWidget.qml'
edit(world,'readonly property var shown:root.cities.slice(0,root.isLarge ? 6:3)', '''property string variant:""
    readonly property bool dials: variant.startsWith("city")
    readonly property var shown:root.cities.slice(0,dials ? (size==="s" || variant==="cityQuarter" || variant==="cityDigital" ? 1:4) : root.isLarge ? 6:3)
    Row {
        anchors.fill:parent
        Repeater {
            model:root.dials ? root.shown:[]
            delegate: ZoneDial {
                required property var modelData
                width:root.width/Math.max(1,root.shown.length)
                height:root.height
                face:root.variant;ink:root.fg
                city:modelData.name
                reading:root.times[modelData.tz] || null
            }
        }
    }''')
edit(world,'    ColumnLayout {\n        anchors.fill: parent','    ColumnLayout {\n        visible:!root.dials\n        anchors.fill: parent')
edit('ui/widgets/types/PersonalClock.qml',"clockEffect || 'solid'", "clockEffect || (composition==='glass' ? 'glass':'solid')")
edit('settingsapp/SettingsContent.qml',"return row(page.title,'navigate'", "return row(page?.title || id,'navigate'")
# Compact appearance tile leaves space for all four bottom-row actions.
text=(root/catalog).read_text()
line=next(row for row in text.splitlines() if 'id: "darkWidget"' in row)
edit(catalog,line,line.replace('w: 2','w: 1'))
text=(root/cc).read_text()
i=text.index('width: root.box*2+root.boxMargin',text.index('id: themeWidget'))
j=text.index('MouseArea {',i)
text=text[:i]+'''width: root.box
                                height: root.box
                                hoverFx: !root.themeOpened
                                hideCause: root.subOpened || root.playerExpanded || root.playerClosing || root.themeClosing
                                Accessible.role: Accessible.Button
                                Accessible.name: I18n.tr("Theme")
                                GalleryPngIcon { anchors.centerIn: parent; iconName:"contrast"; size:27; foreground:"white" }
                                '''+text[j:]
text=text.replace("size: 26; iconName: 'monitor'", "size: 27; iconName: 'snapshot'")
text=text.replace('property bool isPressed: false','''property bool isPressed: false
                        objectName: "control-item-"+widgetId''',1)
save(cc,text)
edit('ui/topbar/statusarea/controlcenter/ControlPreview.qml',"darkWidget:'theme'","darkWidget:'contrast'")
edit('ui/topbar/statusarea/controlcenter/ControlPreview.qml',"adWidget:'phone'","adWidget:'wifi_tethering'")
edit('ui/topbar/statusarea/controlcenter/ControlPreview.qml',"shareWidget:'share'","shareWidget:'capture'")
types='ui/widgets/types/qmldir'
save(types,(root/types).read_text().rstrip()+'\nZoneDial ZoneDial.qml\n')

edit(config,'property bool clockVisible:', 'property bool weatherVisible:false\n                property bool clockVisible:')
edit(area,'        Item {\n            id: _clockWrap','''        Row {
            objectName:"menubar-weather"
            visible:ShellConfig.options.topbar.weatherVisible
            spacing:4
            Layout.alignment:Qt.AlignVCenter
            Image { source:Quickshell.shellDir+"/assets/icons/settings-png/weather.png";width:18;height:18;mipmap:true }
            Text {
                text:WeatherState.available ? Math.round(WeatherState.tempC)+"°" : "—"
                color:TopBarStyle.colorFor(QsWindow.window ? QsWindow.window.screen:null,"right")
                font.pixelSize:13;anchors.verticalCenter:parent.verticalCenter
            }
            HoverHandler{id:weatherHover}
            ToolTip.visible:weatherHover.hovered
            ToolTip.text: WeatherState.available ? WeatherState.city+" · "+WeatherState.description:I18n.tr("Weather")
        }
        Item {
            id: _clockWrap''')
if 'import QtQuick.Controls\n' not in (root/area).read_text():
    edit(area,'import QtQuick.Layouts\n','import QtQuick.Layouts\nimport QtQuick.Controls\n')
edit('ui/settings/pages/TopBarPage.qml','        ConfigSwitch { routeIcon:"../settings-png/spotlight.png";','''        ConfigSwitch {
            routeIcon:"../settings-png/weather.png"
            text:I18n.tr("Show weather in menu bar")
            checked:ShellConfig.options.topbar.weatherVisible
            onToggled:value=>ShellConfig.options.topbar.weatherVisible=value
        }
        ConfigSwitch { routeIcon:"../settings-png/spotlight.png";''')
text=(root/cc).read_text()
i=text.index('Item {',text.index('id: calcWidget'))
j=text.index('MouseArea {',i)
text=text[:i]+'''GalleryPngIcon {anchors.centerIn:parent;size:29;iconName:"keypad";foreground:"white"}
                                '''+text[j:]
for path,glyph,active,size in [('wifi/nm-signal-100-symbolic.svg','wifi','root.wifiOn',26),
                              ('bluetooth/bluetooth.svg','bluetooth','btWidget.btOn',29),
                              ('notch/moon.svg','moon','root.focusOn',25)]:
    pos=text.index('icon: "'+path+'"',text.index('id: wifiWidget'))
    i=text.rindex('CFVI {',0,pos)
    j=text.index('\n',text.index('}',text.index('color:',pos)))
    if glyph=='bluetooth':
        j=text.index('\n',text.index('}',j))
    color='root.focusOn ? "#7662e8" : "#5b5b60"' if glyph=='moon' else active+' ? "#007aff":"#fff"'
    glyph={'wifi':'nearby_wifi','bluetooth':'nearby_bt','moon':'quiet'}[glyph]
    text=text[:i]+f'''GalleryPngIcon {{anchors.centerIn:parent;size:{size};iconName:"{glyph}";foreground:{color}}}'''+text[j:]
text=text.replace('iconName: "stageManager"', 'iconName: "spaces"').replace("iconName: 'timer'", "iconName: 'countdown'")
save(cc,text)
edit(catalog,'title: I18n.tr("KDE Connect")','title: I18n.tr("Nearby sharing")')
edit(cc,"value: root.brtValue","enabled: BrightnessController.available\n                                    value: enabled ? root.brtValue : 0")
shutil.copyfile(here/'monitor_light.py',root/'tools/monitor_light.py')
# A loader initially binds the default size before the chosen variant. Queue
# a fresh zone lookup when the city count changes during a running lookup.
edit(world, 'onShownChanged:if(!refresh.running)refresh.running=true','''property bool repeatLookup:false
    function refreshZones() {
        if (refresh.running) repeatLookup=true
        else refresh.running=true
    }
    onShownChanged: Qt.callLater(refreshZones)''')
edit(world, 'root.times = map','''root.times = map
            if (root.repeatLookup) {
                root.repeatLookup=false
                Qt.callLater(root.refreshZones)
            }''')
edit(world,'    onSizeChanged: refresh.running = true','')
edit(world,'    Connections{target:root;function onWidgetDataChanged(){if(!refresh.running)refresh.running=true}}','''    Connections {target:root;function onWidgetDataChanged(){Qt.callLater(root.refreshZones)}}''')
edit(world,'            model: root.shown','            model: root.dials ? [] : root.shown')
edit('ui/widgets/types/MediaLibraryWidget.qml',' Component.onCompleted:request(playlist.path)', ''' TapHandler {
  enabled:root.allowed && !playlist.video && playlist.path.startsWith("/") && !WidgetState.galleryZone
  onTapped:Qt.openUrlExternally(QuickLookState.urlFor(playlist.path))
 }
 Component.onCompleted:request(playlist.path)''')
# Keep controls legible during backdrop warmup and on compositors without
# native glass. Leave the existing capture and shader pipeline untouched.
edit(cc, 'HoverHandler { id: tileHoverHandler }', '''HoverHandler { id: tileHoverHandler }
                        Rectangle {
                            anchors.fill: parent
                            radius: Math.min(width/2,height/2,boxbutton.radius)
                            visible: !ccBackdrop.glassReady && !ccBackdrop.nativeOverride && !Theme.plainSurfaces && !boxbutton.forceTransparentRim
                            color: "#550e3558"
                            border.color: "#3cffffff"
                        }''')
edit(cc,'MprisState.trackTitle || "Not Playing"','MprisState.trackTitle || I18n.tr("Not Playing")')
edit(cc,'color: boxbutton.isPressed && !boxbutton.editing ? "#990078ff"', 'color: boxbutton.isPressed && !boxbutton.editing ? "#c00078ff"')
edit(cc,'duration:RenderPolicy.ShellMotion.duration(320); easing.type: Easing.OutCubic } }\n                        }\n\n                        Rectangle {',
        'duration:RenderPolicy.ShellMotion.duration(boxbutton.isPressed ? 55:150); easing.type: Easing.OutCubic } }\n                        }\n\n                        Rectangle {')
text=(root/cc).read_text()
text=text.replace('text: root.musicTitle\n','text: root.musicTitle\n                                            fontSizeMode: Text.HorizontalFit; minimumPixelSize: 10\n',1)
save(cc,text)

# Each tile settles around its own center. Keep press and drag scaling independent.
text = (root/cc).read_text()
start = text.index('                    transformOrigin: Item.TopRight\n                    scale: 0.975')
end = text.index('                    ControlPrivacy{', start)
text = text[:start] + '''                    opacity: root.panelVisibility
''' + text[end:]
start = text.index('                    property real showProgress: 0', start)
end = text.index('                    Repeater {', start)
text = text[:start] + text[end:]
save(cc, text)
edit(cc, '    property bool _ccAnimating:false', '''    property real tileZoom: 1.08
    property real edgeReveal: 0
    property real panelVisibility: 0
    readonly property bool _ccAnimating: settle.running || retreat.running
    ParallelAnimation {
        id: settle
        NumberAnimation { target: root; property: "tileZoom"; to: 1; duration: ShellMotion.duration(220); easing.type: Easing.OutCubic }
        NumberAnimation { target: root; property: "edgeReveal"; to: 1; duration: ShellMotion.duration(220); easing.type: Easing.InOutExpo }
        NumberAnimation { target: root; property: "panelVisibility"; to: 1; duration: ShellMotion.duration(120); easing.type: Easing.OutCubic }
    }
    ParallelAnimation {
        id: retreat
        NumberAnimation { target: root; property: "tileZoom"; to: 1.08; duration: ShellMotion.duration(150); easing.type: Easing.InCubic }
        NumberAnimation { target: root; property: "panelVisibility"; to: 0; duration: ShellMotion.duration(120); easing.type: Easing.InCubic }
        onFinished: if (!root.opened) {
            root.edgeReveal = 0
            root.finishControlCenterClose()
        }
    }''')
edit(cc, '            _ccCloseTimer.stop()', '            retreat.stop()')
edit(cc, '            _ccLoaderActive = true\n        } else {\n            _ccCloseTimer.restart()', '''            _ccLoaderActive = true
            settle.start()
        } else {
            settle.stop()
            retreat.start()''')
edit(cc, '''    Timer {
        id: _ccCloseTimer
        interval: root.animationDur
        onTriggered: if(!root.opened && !root._ccAnimating)root.finishControlCenterClose()
    }''', '')
edit(cc, '    readonly property real  glassRimStrength: 1.0', '    readonly property real  glassRimStrength: root.edgeReveal')
edit(cc, '                    component BoxButton: BoxGlass {', '''                    component BoxButton: BoxGlass {
                        transform: Scale {
                            origin.x: boxbutton.width / 2
                            origin.y: boxbutton.height / 2
                            xScale: root.tileZoom
                            yScale: root.tileZoom
                        }''')
edit(cc, 'border.color: "#3cffffff"\n                        }', 'border.color: Qt.rgba(1,1,1,0.235*root.edgeReveal)\n                        }')
# VectorImage only handles the filter artwork. The default magnifier is a PNG.
edit(spot, 'return b + "search.svg"', 'return ""')
edit(spot, 'id: filterVector', '''id: filterVector
                                    Image {
                                        objectName: "spotlight-magnifier"
                                        anchors.fill: parent
                                        visible: !appsFilter.visible && !filterVector.source.toString()
                                        source: Quickshell.shellDir + "/assets/control-gallery/search.png"
                                        fillMode: Image.PreserveAspectFit
                                        mipmap: true
                                    }''')
edit('ui/settings/pages/WifiPage.qml', 'icon: root._signalIcon(NetworkManager.active)', '''icon: NetworkManager.active ? root._signalIcon(NetworkManager.active) : "wifi/nm-signal-100-symbolic.png"
                    opacity: NetworkManager.active ? 1 : .28''')

edit('services/MenuBarMetrics.qml','    readonly property color menuHighlight:', '''    // A popup can overlap labels in its parent, so use a denser layer than the dock.
    readonly property bool solidMenu: !glassEnabled || SettingsPreferences.accessibility.increaseContrast
    readonly property color submenuFill: solidMenu ? (Theme.isLight ? "#fcfcfd" : "#242428")
        : Qt.tint(menuFill, Theme.isLight ? "#91f5f5fa" : "#82171a26")
    readonly property color submenuBorder: SettingsPreferences.accessibility.increaseContrast ? Theme.textSecondary : menuBorder
    readonly property color menuHighlight:''')
for component, old in [
    ('CalculatorApp', "color:app.light ? '#f4f4f4':'#303033';border.color:'#25ffffff'"),
    ('EmojiPicker', 'color:"#303136";border.color:"#40ffffff"'),
    ('EmojiPicker', "color:Theme.isLight ? '#f1f1f4':'#303136';border.width:1;border.color:Theme.cardRim")
]:
    edit('components/'+component+'.qml', old, 'color:MenuBarMetrics.submenuFill;border.color:MenuBarMetrics.submenuBorder')

desktop = 'ui/desktop/DesktopLayer.qml'
# Keep the minus button on the same corner even at the first grid column.
# Desktop icons keep their 4 px gutter. The existing 44 px top offset already
# clears the 32 px menu bar, so no additional top inset is necessary.
state = 'services/WidgetState.qml'
edit(state, 'readonly property int desktopOffsetX: 16', """readonly property int desktopOffsetX: 4
    readonly property int badgeOutset: 7
    readonly property int widgetLeft: Math.max(0, badgeOutset + 4 - desktopOffsetX)
    function widgetY(y, h) {
        return Math.max(0, Math.min(y, areaHeight - h))
    }
    function widgetX(x, w) {
        return Math.max(widgetLeft, Math.min(x, areaWidth - w))
    }""")
edit(desktop, 'anchors.leftMargin: 4\n            anchors.rightMargin: 4',
     'anchors.leftMargin: WidgetState.desktopOffsetX\n            anchors.rightMargin: 4')
# Apply the bounds to old layouts at display time without rewriting widgets.json.
edit(desktop, 'x: slot.spec.x + slot.dragDX',
     'x: slot.resizing ? slot.resizeX : WidgetState.widgetX(slot.spec.x + slot.dragDX, slot.width)')
edit(desktop, 'y: slot.spec.y + slot.dragDY',
     'y: slot.resizing ? slot.resizeY : WidgetState.widgetY(slot.spec.y + slot.dragDY, slot.height)')
edit(desktop, 'WidgetState.sizeOf(slot.spec)', 'WidgetState.desktopSize(slot.spec)')
# Glass captures must use the same bounds as the live widget.
edit('components/glass/DesktopSnapshot.qml', 'x: wl.spec.x\n                y: wl.spec.y',
     """readonly property var dims: WidgetState.desktopSize(wl.spec)
                width: dims.w
                height: dims.h
                x: WidgetState.widgetX(wl.spec.x, width)
                y: WidgetState.widgetY(wl.spec.y, dims.h)""")
for axis in ('x', 'cx'):
    edit(state, f'var {axis} = c * root.step', f'var {axis} = Math.max(root.widgetLeft, c * root.step)')
for prefix in ('return ', 'return best || '):
    edit(state, prefix+'{ x: 0, y: 0 }', prefix+'{ x: root.widgetLeft, y: 0 }')
edit(state, 'if (x < o.x + d.w && x + w > o.x && y < o.y + d.h && y + h > o.y) return true',
     '''const ox = root.widgetX(o.x, d.w), oy = root.widgetY(o.y, d.h)
            if (x < ox + d.w && x + w > ox && y < oy + d.h && y + h > oy) return true''')
edit(state, 'Math.max(0,Math.min(x,root.areaWidth-d.w))', 'root.widgetX(x, d.w)')
edit(state, 'Math.max(0, Math.min(Math.round(x / root.step) * root.step, root.areaWidth - d.w))',
     'root.widgetX(Math.round(x / root.step) * root.step, d.w)')
edit(state, 'nx = Math.max(0, Math.min(nx, root.areaWidth - d.w))', 'nx = root.widgetX(nx, d.w)')
edit(state, 'if (next.x + d.w > root.areaWidth', 'next.x = Math.max(root.widgetLeft, next.x)\n            if (next.x + d.w > root.areaWidth')
# Fit actual desktop entries without changing gallery and notification sizes.
edit(state, 'var d = root.sizeOf(o)', 'var d = root.desktopSize(o)')
edit(state, 'var d = root.sizeOf(list[i])', 'var d = root.desktopSize(list[i])')
edit(state, 'root.freeSlot(list, "", size)', 'root.freeSlot(list, "", entry)')
edit(state, 'var d = root.sizeOf(size)\n            next.x', 'var d = root.desktopSize(next)\n            next.x')
edit(state, 'root.freeSlot(list, id, size)', 'root.freeSlot(list, id, next)')
edit(state, 'var p = root.snap(size, x, y, free)', '''const spec = {type,variant,size}
        const p = root.snap(spec, x, y, free)
        const d = root.desktopSize(spec)
        if (!(free && root.allowCtrlFreePlacement) && root.collides(list,"",p.x,p.y,d.w,d.h)) return''')
# freeSlot, nearestFree and snap all accept either an entry or a preset.
save(state, (root/state).read_text().replace('var d = root.sizeOf(size)', 'var d = root.desktopSize(size)'))
for item in ('dragSpec','spec'):
    text = (root/desktop).read_text()
    text = text.replace(f'WidgetState.sizeOf({item}.size)', f'WidgetState.desktopSize({item})')
    save(desktop, text.replace(f'WidgetState.snap({item}.size,', f'WidgetState.snap({item},'))
edit(desktop, 'WidgetView{visible:!!parent.dragSpec;', 'WidgetView{anchors.fill:parent;visible:!!parent.dragSpec;')
edit(gallery, 'const shape=WidgetState.sizeOf(d.size)', 'const shape=WidgetState.desktopSize(d)')
edit(gallery, 'scale:ownerSlot ? ownerSlot.scale:1', '''width:ownerSlot ? ownerSlot.width:0
     height:ownerSlot ? ownerSlot.height:0
     scale:ownerSlot ? ownerSlot.scale:1''')
# Custom resizing can shrink an L model into an S-sized card. Switch its
# internal layout, keeping the user's preferred preset intact for later.
edit('services/WidgetRegistry.qml', '    function sizesOf(type, variant) {', '''    function layoutSize(entry, width, height) {
        const preferred = entry.size
        if (preferred !== "l" && preferred !== "m") return preferred
        const model = root.resolve(entry)
        const sizes = root.sizesOf(model.type, model.variant)
        if (width < 320 && sizes.includes("s")) return "s"
        if (preferred === "l" && height < 320 && sizes.includes("m")) return "m"
        return preferred
    }

    function sizesOf(type, variant) {''')
for view in ('WidgetView','WidgetSnapshot'):
    edit('ui/widgets/'+view+'.qml', 'return root.widgetData.size })',
         'return WidgetRegistry.layoutSize(root.widgetData, root.width, root.height) })')
# All desktop widgets already use custom dimensions in WidgetState.sizeOf.
for file, key in [(desktop,'slot.spec.type'),('services/WidgetState.qml','widget.type')]:
    text = (root/file).read_text()
    guard = re.search(r"\['personalclock','image',[^\n\]]+\]\.includes\("+re.escape(key)+r"\)", text)
    edit(file, guard[0], 'slot.enabled' if file==desktop else '!widget.locked')

shutil.copyfile(here/'WidgetColorSurface.qml',root/'ui/widgets/WidgetColorSurface.qml')
with (root/'ui/widgets/qmldir').open('a') as f:
    f.write('\nWidgetColorSurface WidgetColorSurface.qml\n')
edit('ui/widgets/WidgetPalette.qml', "readonly property bool light:root.theme==='light' ||",
     "readonly property bool light:root.theme==='light' || root.theme!=='color' &&")
for name in ('WidgetView','WidgetSnapshot'):
    file = 'ui/widgets/'+name+'.qml'
    edit(file, 'readonly property string material:root.widgetData.material ||', '''readonly property bool colored:style==="color" && resolved.type!=="weather"
    readonly property string material:colored ? "color" : (root.widgetData.material!=="auto" && root.widgetData.material) ||''')
    edit(file, '    WidgetPalette {', '''    Loader {
        anchors.fill: parent
        active: root.colored
        sourceComponent: WidgetColorSurface { dataItem:root.widgetData; kind:root.resolved.type }
    }

    WidgetPalette {''')
    if name=='WidgetSnapshot':
        edit(file,'visible:root.material!=="transparent"','visible:!root.colored && root.material!=="transparent"')
for name in ('WidgetSettings','WidgetGallery','DesktopSettings'):
    file = 'ui/widgets/'+name+'.qml'
    if (root/file).exists():
        save(file,(root/file).read_text().replace("'Full Color','Clear'", "'Full Color','Liquid Glass'"))
edit('services/WidgetRegistry.qml','label = v.sizes.length > 1 ? v.title + " " + label : v.title',
     'label = I18n.tr(v.title) + (v.sizes.length > 1 ? " " + I18n.tr(label) : "")')

edit('island-shelf/ShelfMenu.qml',"color:Theme.isLight ? '#fcfcfd':'#29292e'",'color:MenuBarMetrics.submenuFill')
edit('island-shelf/ShelfMenu.qml',"border.width:1;border.color:Theme.isLight ? '#1a000000':'#21ffffff'",
     'border.width:SettingsPreferences.accessibility.increaseContrast ? 2:1;border.color:MenuBarMetrics.submenuBorder')
# The editor layout pass strips translation calls before splitting its sections.
editor = 'ui/widgets/WidgetSettings.qml'
edit(editor, "text:WidgetRegistry.info(root.entry.type)?.title || 'Widget'",
     "text:I18n.tr(WidgetRegistry.info(root.entry.type)?.title || 'Widget')")
for label in ('Choose music','Choose cover','Choose LRC','Choose media'):
    edit(editor,repr(label),f"I18n.tr({label!r})")
for label in ('Audio','Lyrics','Images','Media'):
    edit(editor, f"['{label} (*", f"[I18n.tr('{label}')+' (*")
for label in ('%1 selected files','No media selected','No audio selected','Remove media file'):
    edit('ui/widgets/CreativeWidgetEditor.qml',repr(label),f"I18n.tr({label!r})")

# Keep saved legacy glass entries selected while exposing the gallery styles.
state = 'services/WidgetState.qml'
edit(state,'var current = widget.theme || "glass"', 'var current = widget.theme || "auto"')
edit(state,'{ label: I18n.tr("Glass"), action: "theme:glass", checkable: true, checked: current === "glass" }',
     '''{ label: I18n.tr("Automatic"), action: "theme:auto", checkable: true, checked: current === "auto" },
                { label: I18n.tr("Full Color"), action: "theme:color", checkable: true, checked: current === "color" },
                { label: I18n.tr("Liquid Glass"), action: "theme:clear", checkable: true, checked: current === "clear" || current === "glass" },
                { label: I18n.tr("Tinted"), action: "theme:tinted", checkable: true, checked: current === "tinted" }''')
