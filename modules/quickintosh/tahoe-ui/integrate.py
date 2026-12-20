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
edit(state, 'entry.x = p.x', '''const dims = root.sizeOf(size)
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
edit(area, '        BTDeviceTray {', '''        Item {
            objectName: "menubar-target-brightness"
            visible: ShellConfig.options.topbar.brightnessVisible && BrightnessController.available
            onVisibleChanged: if (!visible) StatusMenuState.brightnessOpened=false
            implicitWidth: 17 + 2 * MenuBarMetrics.controlPadding
            implicitHeight: MenuBarMetrics.controlHeight
            Layout.alignment: Qt.AlignVCenter
            Accessible.role: Accessible.Button
            Accessible.name: I18n.tr("Display")
            function toggle(){StatusMenuState.openBrightness(mapToItem(null,width/2,0).x)}
            Accessible.onPressAction: toggle()
            GalleryPngIcon {
                anchors.centerIn: parent; iconName: "monitor"; size: 16
                foreground: TopBarStyle.colorFor(QsWindow.window ? QsWindow.window.screen:null,"right")
            }
            MouseArea {anchors.fill:parent;onClicked:parent.toggle()}
            BarMenuHighlight {active: StatusMenuState.brightnessOpened}
        }
        BTDeviceTray {''')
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
