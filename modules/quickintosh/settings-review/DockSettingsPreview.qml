pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import Quickshell
import qs.services

Rectangle {
    id: preview
    objectName: "settings-dock-preview"
    Layout.fillWidth: true
    readonly property var config: ShellConfig.options.dockAppearance
    readonly property bool vertical: config.position !== "bottom"
    readonly property bool onLeft: config.position === "left"
    readonly property real edge: Math.min(14 + config.iconSize * .48, (width-52)/6)
    readonly property real zoom: config.magnificationEnabled ? config.magnification : 1
    readonly property bool motion: !SettingsPreferences.accessibility.reduceMotion
    readonly property string appPath: Quickshell.shellDir + '/assets/icons_desktop/MacTahoe/apps/scalable/'
    readonly property var icons: [Quickshell.shellDir+'/assets/pngs/launchpad.png',appPath+'file-manager.svg',
                                  appPath+'utilities-terminal.svg',appPath+'preferences-system.svg']
    implicitHeight: vertical ? Math.ceil(edge*6+42) : Math.ceil(edge*2+38)
    radius: 14
    clip: true
    color: Theme.isLight ? '#d5e2ef' : '#141b26'
    Accessible.name: I18n.tr('Dock')
    Rectangle {
        id: tray
        visible: preview.config.enable
        x: !preview.vertical ? (preview.width-width)/2 : preview.onLeft ? 12 : preview.width-width-12
        y: preview.vertical ? (preview.height-height)/2 : preview.height-height-12
        width: grid.width+16
        height: grid.height+16
        radius: Math.min(20,preview.edge*.43)
        color: Theme.isLight ? '#b0ffffff' : '#c32b323b'
        border.color: Theme.isLight ? '#25000000' : '#55ffffff'
        Grid {
            id: grid
            x: 8; y: 8
            columns: preview.vertical ? 1 : preview.icons.length
            spacing: 4
            Repeater {
                model: preview.icons
                delegate: Item {
                    id: slot
                    required property string modelData
                    required property int index
                    readonly property real pointer: preview.vertical ? hover.point.position.y : hover.point.position.x
                    readonly property real center: (preview.vertical ? y : x) + preview.edge/2
                    readonly property real distance: Math.abs(pointer-center)/(preview.edge+4)
                    readonly property real factor: hover.hovered ? 1+(preview.zoom-1)*Math.max(0,1-distance/1.45) : 1
                    width: preview.vertical ? preview.edge : picture.width
                    height: preview.vertical ? picture.height : preview.edge
                    Image {
                        id: picture
                        objectName: 'dock-preview-icon-'+slot.index
                        source: slot.modelData
                        sourceSize: Qt.size(192,192)
                        smooth: true
                        mipmap: true
                        width: preview.edge*slot.factor
                        height: width
                        x: preview.vertical && !preview.onLeft ? preview.edge-width : 0
                        y: preview.vertical ? 0 : preview.edge-height
                        Behavior on width { enabled: preview.motion; NumberAnimation { duration: 110; easing.type: Easing.OutCubic } }
                    }
                    Rectangle {
                        visible: preview.config.showIndicators && (slot.index===1 || slot.index===3)
                        width: 4; height: 4; radius: 2; color: Theme.textPrimary
                        x: preview.vertical ? (preview.onLeft ? -5 : slot.width+1) : (slot.width-width)/2
                        y: preview.vertical ? (slot.height-height)/2 : slot.height+1
                    }
                }
            }
        }
        HoverHandler { id: hover; parent: grid }
    }
    Text {
        visible: !tray.visible
        anchors.centerIn: parent
        text: I18n.tr('Dock is hidden')
        color: Theme.textSecondary
        font.pixelSize: 13
    }
}
